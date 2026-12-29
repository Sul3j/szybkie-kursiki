"""Kolorowanie kodu po stronie serwera (Pygments).

Lekcje, zadania, quizy i wpisy trzymają bloki kodu jako znaczniki
<div class="monaco-code-block" data-language="…" data-code="…"></div>
(tak zapisuje je lesson_render.py i modele, w zadaniach są też w bazie). Filtr `code_blocks` zamienia je przy
wyświetlaniu na zwykłe <pre><code>, więc strona nie ładuje edytora Monaco, a wyszukiwarki widzą kod jako tekst.
Style: css/code.css, przycisk „Kopiuj”: js/script.js.
"""
import hashlib
import html as html_lib
import re

from django.core.cache import cache
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import get_lexer_by_name
from pygments.lexers.php import PhpLexer
from pygments.lexers.special import TextLexer
from pygments.util import ClassNotFound

PLACEHOLDER_RE = re.compile(
    r'<div class="monaco-code-block" data-language="([^"]*)" data-code="([^"]*)"></div>'
)

# język z markdownu -> lekser Pygments, gdy nazwy się różnią
LEXERS = {
    'shell': 'bash', 'plaintext': 'text', 'csv': 'text', 'sql': 'mysql', 'django': 'html+django',
    'dockerfile': 'docker', '': 'text',
}
LABELS = {
    'sql': 'SQL', 'mysql': 'SQL', 'csharp': 'C#', 'cpp': 'C++', 'c': 'C', 'python': 'Python',
    'javascript': 'JavaScript', 'typescript': 'TypeScript', 'html': 'HTML', 'css': 'CSS', 'php': 'PHP',
    'shell': 'Terminal', 'bash': 'Terminal', 'powershell': 'PowerShell', 'json': 'JSON', 'xml': 'XML',
    'yaml': 'YAML', 'java': 'Java', 'markdown': 'Markdown', 'dockerfile': 'Dockerfile', 'ini': 'Konfiguracja',
    'plaintext': 'Tekst', 'text': 'Tekst', 'csv': 'CSV', 'diff': 'Diff', 'django': 'Szablon Django', 'batch': 'CMD', 'bat': 'CMD', 'nginx': 'Konfiguracja', '': 'Kod',
}
CACHE_TIMEOUT = 24 * 3600


def _lexer(language, code):
    options = {'stripnl': False, 'ensurenl': True}
    if language == 'php' and '<?' in code:
        return get_lexer_by_name('html+php', **options)
    if language == 'php':
        return PhpLexer(startinline=True, **options)
    try:
        return get_lexer_by_name(LEXERS.get(language, language), **options)
    except ClassNotFound:
        return TextLexer(**options)


def render_code(language, code):
    language = (language or '').lower()
    code = code.replace('\r\n', '\n').strip('\n').rstrip()
    body = highlight(code, _lexer(language, code), HtmlFormatter(nowrap=True)).rstrip('\n')
    lines = body.split('\n')
    # numer wiersza rysuje CSS (::before), więc nie trafia do schowka ani do treści strony
    rows = '\n'.join(f'<span class="cl">{line}</span>' for line in lines)
    single = ' is-single' if len(lines) == 1 else ''
    return (
        f'<div class="code-block{single}">'
        f'<div class="code-header"><span class="code-lang">{html_lib.escape(LABELS.get(language, language.upper()))}</span>'
        '<button type="button" class="code-copy" aria-label="Kopiuj kod">'
        '<i class="far fa-copy" aria-hidden="true"></i><span>Kopiuj</span></button></div>'
        f'<pre tabindex="0"><code>{rows}</code></pre></div>'
    )


def render_code_blocks(html):
    if not html or 'monaco-code-block' not in html:
        return html or ''
    key = 'code:' + hashlib.sha1(html.encode()).hexdigest()
    out = cache.get(key)
    if out is None:
        out = PLACEHOLDER_RE.sub(lambda m: render_code(m.group(1), html_lib.unescape(m.group(2))), html)
        cache.set(key, out, CACHE_TIMEOUT)
    return out
