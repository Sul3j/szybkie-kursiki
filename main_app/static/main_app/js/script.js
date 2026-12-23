/* Wspólny skrypt: motyw, menu, przycisk „do góry”, kopiowanie kodu, ikony spoza podzbioru. Motyw początkowy ustawia base.html. */
(function () {
    'use strict';

    const root = document.documentElement;
    const icons = document.currentScript && document.currentScript.dataset.icons;

    document.getElementById('themeToggle')?.addEventListener('click', () => {
        const dark = root.classList.toggle('dark-mode');
        try { localStorage.setItem('theme', dark ? 'dark' : 'light'); } catch (e) { /* tryb prywatny */ }
    });

    // --- menu na telefonie ---
    const nav = document.getElementById('mainNav');
    const toggle = document.getElementById('menuToggle');
    if (nav && toggle) {
        const setMenu = open => {
            nav.classList.toggle('active', open);
            toggle.setAttribute('aria-expanded', String(open));
            document.body.classList.toggle('menu-open', open);
        };
        const isOpen = () => nav.classList.contains('active');
        toggle.addEventListener('click', () => setMenu(!isOpen()));
        nav.addEventListener('click', e => { if (e.target.closest('a')) setMenu(false); });
        document.addEventListener('click', e => { if (isOpen() && !e.target.closest('.header')) setMenu(false); });
        document.addEventListener('keydown', e => {
            if (e.key === 'Escape' && isOpen()) { setMenu(false); toggle.focus(); }
        });
        window.matchMedia('(min-width: 861px)').addEventListener('change', () => setMenu(false));
    }

    // --- do góry ---
    const up = document.getElementById('scrollToTop');
    if (up) {
        window.addEventListener('scroll', () => up.classList.toggle('show', window.scrollY > 700), { passive: true });
        up.addEventListener('click', () => window.scrollTo({ top: 0 }));
    }

    // --- kopiowanie kodu ---
    document.addEventListener('click', e => {
        const btn = e.target.closest('.code-copy');
        if (!btn) return;
        const code = Array.from(btn.closest('.code-block').querySelectorAll('.cl'), l => l.textContent).join('\n');
        const say = text => {
            const label = btn.querySelector('span');
            label.textContent = text;
            setTimeout(() => { label.textContent = 'Kopiuj'; btn.classList.remove('copied'); }, 2000);
        };
        navigator.clipboard.writeText(code).then(() => { btn.classList.add('copied'); say('Skopiowano'); }, () => say('Nie udało się'));
    });

    // --- ikona dodana w panelu, której nie ma w icons.css: dogrywamy pełny Font Awesome ---
    const missing = Array.from(document.querySelectorAll('i[class*="fa-"]'))
        .some(i => getComputedStyle(i, '::before').content === 'none' && getComputedStyle(i).display !== 'none' && i.closest('[hidden]') === null);
    if (icons && missing) {
        const link = document.createElement('link');
        link.rel = 'stylesheet';
        link.href = icons;
        document.head.appendChild(link);
    }
})();
