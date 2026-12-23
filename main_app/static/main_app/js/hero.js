/*
 * Hero: makieta edytora VS Code.
 * Trzy pliki (zakładki i Explorer są klikalne). Kod jest wpisywany znak po znaku,
 * a bez interakcji edytor sam przechodzi do kolejnego pliku.
 */
(function () {
    'use strict';

    const FILES = [
        {
            name: 'scraper.py',
            language: 'Python',
            formatter: 'Ruff',
            syntax: 'python',
            code: [
                'import requests',
                'from bs4 import BeautifulSoup',
                '',
                'def scrape_titles(url):',
                '    html = requests.get(url).text',
                '    soup = BeautifulSoup(html, "lxml")',
                '    return [h.text for h in soup("h2")]',
                '',
                'print(scrape_titles("https://example.com"))',
            ].join('\n'),
        },
        {
            name: 'app.js',
            language: 'JavaScript',
            formatter: 'Prettier',
            syntax: 'js',
            code: [
                'const list = document.querySelector("ul");',
                '',
                'async function loadCourses() {',
                '  const res = await fetch("/api/courses");',
                '  const courses = await res.json();',
                '  list.innerHTML = courses',
                '    .map((c) => `<li>${c.title}</li>`)',
                '    .join("");',
                '}',
                '',
                'loadCourses();',
            ].join('\n'),
        },
        {
            name: 'database.sql',
            language: 'MySQL',
            formatter: 'SQLFluff',
            syntax: 'sql',
            code: [
                '-- Najlepiej sprzedające się produkty',
                'SELECT p.nazwa, SUM(z.ilosc) AS sprzedano',
                'FROM produkty p',
                'JOIN zamowienia z ON z.produkt_id = p.id',
                'GROUP BY p.nazwa',
                'ORDER BY sprzedano DESC',
                'LIMIT 5;',
            ].join('\n'),
        },
    ];

    const KEYWORDS = {
        python: ['import', 'from', 'def', 'return', 'for', 'in', 'if', 'else', 'class', 'with', 'as', 'None', 'True', 'False'],
        js: ['const', 'let', 'var', 'async', 'await', 'function', 'return', 'if', 'else', 'for', 'of', 'new', 'class', 'import', 'export'],
        sql: ['SELECT', 'FROM', 'JOIN', 'ON', 'WHERE', 'GROUP', 'BY', 'ORDER', 'DESC', 'ASC', 'LIMIT', 'AS', 'AND', 'OR', 'INSERT', 'INTO', 'VALUES', 'UPDATE', 'SET', 'DELETE'],
    };
    const BUILTINS = {
        python: ['print', 'len', 'range'],
        js: ['document', 'console', 'window'],
        sql: ['SUM', 'COUNT', 'AVG', 'MIN', 'MAX'],
    };
    const COMMENT = { python: '#', js: '//', sql: '--' };

    const TYPE_DELAY = 18;     // ms na znak
    const PAUSE_AFTER = 3500;  // ms przerwy przed kolejnym plikiem

    /* Prosty tokenizer: zwraca listę [klasa, tekst]. */
    function tokenize(code, syntax) {
        const kw = KEYWORDS[syntax];
        const builtins = BUILTINS[syntax];
        const c = COMMENT[syntax].replace(/[/]/g, '\\/');
        const re = new RegExp(
            '(' + c + '.*)' +                                       // 1 komentarz
            '|("(?:\\\\.|[^"\\\\])*"|\'(?:\\\\.|[^\'\\\\])*\'|`[^`]*`)' + // 2 tekst
            '|(\\b\\d+(?:\\.\\d+)?\\b)' +                            // 3 liczba
            '|([A-Za-z_][\\w]*)' +                                   // 4 słowo
            '|(=>|[=+\\-*/<>!.])',                                   // 5 operator
            'g'
        );
        const out = [];
        let last = 0;
        let m;
        while ((m = re.exec(code)) !== null) {
            if (m.index > last) out.push(['', code.slice(last, m.index)]);
            let cls = '';
            if (m[1]) cls = 'vscode-comment';
            else if (m[2]) cls = 'vscode-string';
            else if (m[3]) cls = 'vscode-number';
            else if (m[4]) {
                const word = m[4];
                const next = code.charAt(re.lastIndex);
                const isKw = syntax === 'sql' ? kw.indexOf(word.toUpperCase()) !== -1 && word === word.toUpperCase() : kw.indexOf(word) !== -1;
                if (isKw) cls = 'vscode-keyword';
                else if (builtins.indexOf(word) !== -1 || next === '(') cls = 'vscode-function';
                else if (/^[A-Z]/.test(word) && syntax !== 'sql') cls = 'vscode-class';
            } else if (m[5]) cls = 'vscode-operator';
            out.push([cls, m[0]]);
            last = re.lastIndex;
        }
        if (last < code.length) out.push(['', code.slice(last)]);
        return out;
    }

    function escapeHtml(text) {
        return text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
    }

    function init() {
        const codeEl = document.getElementById('vscode-code');
        if (!codeEl) return;

        const lineNumbersEl = document.getElementById('vscode-line-numbers');
        const editorEl = document.querySelector('.vscode-editor');
        const filenameEl = document.getElementById('vscode-filename');
        const languageEl = document.getElementById('vscode-language');
        const formatterEl = document.getElementById('vscode-formatter');
        const tabs = Array.prototype.slice.call(document.querySelectorAll('.vscode-tab[data-file]'));
        const explorerFiles = Array.prototype.slice.call(document.querySelectorAll('.vscode-file[data-file]'));

        const reduceMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
        const tokens = FILES.map(function (f) { return tokenize(f.code, f.syntax); });

        let current = 0;
        let typed = 0;
        let timer = null;
        let autoplay = !reduceMotion;

        function render(index, chars, withCursor) {
            const parts = tokens[index];
            let html = '';
            let left = chars;
            for (let i = 0; i < parts.length && left > 0; i++) {
                const text = parts[i][1].slice(0, left);
                left -= text.length;
                html += parts[i][0] ? '<span class="' + parts[i][0] + '">' + escapeHtml(text) + '</span>' : escapeHtml(text);
            }
            const lines = html.split('\n');
            if (withCursor) lines[lines.length - 1] += '<span class="vscode-cursor"></span>';
            codeEl.innerHTML = lines.map(function (line) {
                return '<div class="vscode-code-line">' + (line || ' ') + '</div>';
            }).join('');

            const count = Math.max(lines.length, 10);
            if (lineNumbersEl.childElementCount !== count) {
                let nums = '';
                for (let n = 1; n <= count; n++) nums += '<div class="vscode-line-number">' + n + '</div>';
                lineNumbersEl.innerHTML = nums;
            }
        }

        function select(index) {
            const file = FILES[index];
            current = index;
            typed = 0;
            filenameEl.textContent = file.name;
            languageEl.textContent = file.language;
            if (formatterEl) formatterEl.textContent = file.formatter;
            tabs.forEach(function (tab, i) {
                const active = i === index;
                tab.classList.toggle('vscode-tab-active', active);
                tab.setAttribute('aria-selected', active ? 'true' : 'false');
            });
            explorerFiles.forEach(function (el, i) {
                el.classList.toggle('vscode-file-active', i === index);
            });
            if (editorEl) editorEl.scrollTop = 0;
        }

        function step() {
            const total = FILES[current].code.length;
            if (typed < total) {
                typed++;
                render(current, typed, true);
                timer = setTimeout(step, FILES[current].code.charAt(typed - 1) === '\n' ? TYPE_DELAY * 4 : TYPE_DELAY);
            } else {
                render(current, total, false);
                if (autoplay) {
                    timer = setTimeout(function () {
                        select((current + 1) % FILES.length);
                        step();
                    }, PAUSE_AFTER);
                }
            }
        }

        function open(index, fromUser) {
            clearTimeout(timer);
            if (fromUser) autoplay = false; // użytkownik wybrał plik: zostajemy na nim
            select(index);
            if (reduceMotion) {
                render(index, FILES[index].code.length, false);
            } else {
                step();
            }
        }

        tabs.concat(explorerFiles).forEach(function (el) {
            el.addEventListener('click', function () {
                open(parseInt(el.getAttribute('data-file'), 10), true);
            });
        });

        // Strzałki w pasku zakładek (role="tablist")
        tabs.forEach(function (tab, i) {
            tab.addEventListener('keydown', function (e) {
                if (e.key !== 'ArrowRight' && e.key !== 'ArrowLeft') return;
                e.preventDefault();
                const next = (i + (e.key === 'ArrowRight' ? 1 : tabs.length - 1)) % tabs.length;
                tabs[next].focus();
                open(next, true);
            });
        });

        open(0, false);
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }
})();

// Mini-quiz pod edytorem
(function () {
    'use strict';
    const quiz = document.getElementById('heroQuiz');
    if (!quiz) return;
    const hint = quiz.querySelector('.hero-quiz-hint');
    const buttons = Array.from(quiz.querySelectorAll('button'));
    quiz.addEventListener('submit', e => e.preventDefault());
    buttons.forEach(btn => btn.addEventListener('click', () => {
        const ok = 'ok' in btn.dataset;
        buttons.forEach(b => b.classList.remove('is-ok', 'is-bad'));
        btn.classList.add(ok ? 'is-ok' : 'is-bad');
        hint.className = 'hero-quiz-hint ' + (ok ? 'is-ok' : 'is-bad');
        hint.textContent = btn.dataset.hint;
    }));
})();
