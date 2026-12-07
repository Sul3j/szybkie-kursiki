"""Zamiana Markdownu lekcji na HTML.

Moduł nie zależy od Django, więc da się go testować i podglądać poza aplikacją.

Poza zwykłym Markdownem obsługuje:
* bloki kodu  ```html, ```css, ```sql ...  -> kontener edytora Monaco (monaco-init.js),
* blok        ```tree                      -> graficzne drzewo plików i folderów,
* schematy pisane wprost w HTML (klasy .dg-*, style w lesson_diagrams.css),
* numerację nagłówków „## 1. Tytuł” (numer w osobnym znaczniku),
* sekcję „## Podsumowanie” (ramka z listą najważniejszych punktów).
"""
import html as html_lib
import re

import markdown

MD_EXTENSIONS = [
    'markdown.extensions.extra',
    'markdown.extensions.fenced_code',
    'markdown.extensions.toc',
]

LANGUAGE_MAP = {
    'py': 'python',
    'js': 'javascript',
    'ts': 'typescript',
    'bash': 'shell',
    'sh': 'shell',
    'yml': 'yaml',
    'docker': 'dockerfile',
    'cs': 'csharp',
    'c++': 'cpp',
}

CODE_BLOCK_RE = re.compile(r'<pre><code class="language-(.*?)">(.*?)</code></pre>', re.DOTALL)
H2_NUMBER_RE = re.compile(r'<h2([^>]*)>(\d+)\.\s+')
SUMMARY_RE = re.compile(r'(<h2[^>]*>Podsumowanie</h2>)(.*?)(?=<h2|<hr|\Z)', re.DOTALL)


def render_lesson_markdown(text):
    if not text:
        return ''
    out = markdown.markdown(text, extensions=MD_EXTENSIONS)
    out = CODE_BLOCK_RE.sub(_render_code_block, out)
    out = H2_NUMBER_RE.sub(r'<h2\1><span class="h-num">\2.</span> ', out)
    out = SUMMARY_RE.sub(r'<section class="lesson-summary">\1\2</section>', out, count=1)
    return out


def _render_code_block(match):
    language = match.group(1).lower()
    code = html_lib.unescape(match.group(2))
    if language == 'tree':
        return render_file_tree(code)
    language = LANGUAGE_MAP.get(language, language)
    return (
        f'<div class="monaco-code-block" data-language="{html_lib.escape(language)}" '
        f'data-code="{html_lib.escape(code)}"></div>'
    )


# --- Drzewo plików -----------------------------------------------------------

TREE_LINE_RE = re.compile(r'^((?:[│|]\s{2,3}|\s{3,4})*)(?:[├└]──\s?|[|`]--\s?)?(.*)$')

FILE_ICONS = {
    'html': ('fa-brands fa-html5', 'html'),
    'htm': ('fa-brands fa-html5', 'html'),
    'css': ('fa-brands fa-css3-alt', 'css'),
    'js': ('fa-brands fa-js', 'js'),
    'php': ('fa-brands fa-php', 'php'),
    'py': ('fa-brands fa-python', 'py'),
    'sql': ('fa-solid fa-database', 'sql'),
    'json': ('fa-solid fa-file-code', 'code'),
    'md': ('fa-solid fa-file-lines', 'text'),
    'txt': ('fa-solid fa-file-lines', 'text'),
    'pdf': ('fa-solid fa-file-pdf', 'pdf'),
    'png': ('fa-solid fa-file-image', 'img'),
    'jpg': ('fa-solid fa-file-image', 'img'),
    'jpeg': ('fa-solid fa-file-image', 'img'),
    'gif': ('fa-solid fa-file-image', 'img'),
    'webp': ('fa-solid fa-file-image', 'img'),
    'avif': ('fa-solid fa-file-image', 'img'),
    'svg': ('fa-solid fa-bezier-curve', 'img'),
    'ico': ('fa-solid fa-file-image', 'img'),
    'mp4': ('fa-solid fa-file-video', 'media'),
    'webm': ('fa-solid fa-file-video', 'media'),
    'mp3': ('fa-solid fa-file-audio', 'media'),
    'vtt': ('fa-solid fa-closed-captioning', 'text'),
    'zip': ('fa-solid fa-file-zipper', 'text'),
    'gz': ('fa-solid fa-file-zipper', 'text'),
}


def _split_comment(text):
    """„plik.css   (opcjonalnie)” albo „plik.css  # opis” -> (nazwa, opis)."""
    m = re.match(r'^(.*?)(?:\s{2,}|\s+(?=#|\())(#\s*)?(.*)$', text)
    if m and m.group(3) and (m.group(2) or m.group(3).startswith('(') or re.search(r'\s{2,}', text)):
        return m.group(1).strip(), m.group(3).strip()
    return text.strip(), ''


def render_file_tree(code):
    rows = []
    for raw in code.rstrip('\n').split('\n'):
        if not raw.strip():
            continue
        m = TREE_LINE_RE.match(raw.rstrip())
        indent, name = m.group(1), m.group(2)
        connector = raw[len(indent):len(indent) + 1] in '├└|`' and name != raw.strip()
        depth = len(indent) // 4 + (1 if connector else 0)
        rows.append((depth, name))

    parts = ['<div class="dg dg-tree-wrap"><ul class="dg-tree">']
    for i, (depth, text) in enumerate(rows):
        name, note = _split_comment(text)
        is_dir = name.endswith('/') or (i + 1 < len(rows) and rows[i + 1][0] > depth)
        if is_dir:
            icon, kind = 'fa-solid fa-folder-open', 'dir'
        else:
            ext = name.rsplit('.', 1)[-1].lower() if '.' in name else ''
            icon, kind = FILE_ICONS.get(ext, ('fa-regular fa-file', 'text'))
        note_html = f'<span class="t-note">{html_lib.escape(note)}</span>' if note else ''
        parts.append(
            f'<li class="t-{kind}" style="--d:{depth}"><i class="{icon}"></i>'
            f'<span class="t-name">{html_lib.escape(name)}</span>{note_html}</li>'
        )
    parts.append('</ul></div>')
    return ''.join(parts)
