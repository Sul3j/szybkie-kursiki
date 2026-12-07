// Wygoda czytania lekcji: pasek postępu, spis treści, przewijane tabele
(function () {
    'use strict';

    const body = document.getElementById('lessonBody');

    // --- Tabele: opakowanie, żeby na wąskim ekranie przewijały się w bok ---
    if (body) {
        body.querySelectorAll('table').forEach(table => {
            if (table.parentElement.classList.contains('table-wrap') || table.closest('.dg')) return;
            const wrap = document.createElement('div');
            wrap.className = 'table-wrap';
            table.parentNode.insertBefore(wrap, table);
            wrap.appendChild(table);
        });
    }

    // --- Pasek postępu czytania ---
    const bar = document.getElementById('readingProgress');
    const article = document.querySelector('.lesson-content');
    if (bar && article) {
        let ticking = false;
        const update = () => {
            const rect = article.getBoundingClientRect();
            const total = rect.height - window.innerHeight;
            const progress = total > 0 ? Math.min(1, Math.max(0, -rect.top / total)) : 1;
            bar.style.transform = `scaleX(${progress})`;
            ticking = false;
        };
        window.addEventListener('scroll', () => {
            if (!ticking) {
                ticking = true;
                requestAnimationFrame(update);
            }
        }, { passive: true });
        window.addEventListener('resize', update);
        update();
    }

    // --- Spis treści (nagłówki h2), widoczny na szerokich ekranach ---
    const toc = document.getElementById('lessonToc');
    const list = document.getElementById('lessonTocList');
    if (!body || !toc || !list) return;

    const headings = Array.from(body.querySelectorAll('h2'));
    if (headings.length < 3) return;

    const used = new Set();
    const slugify = text => text
        .toLowerCase()
        .normalize('NFD').replace(/[̀-ͯ]/g, '')
        .replace(/ł/g, 'l')
        .replace(/[^a-z0-9]+/g, '-')
        .replace(/^-+|-+$/g, '') || 'sekcja';

    const links = headings.map(h => {
        if (!h.id) {
            let id = slugify(h.textContent);
            let n = 2;
            while (used.has(id) || document.getElementById(id)) id = `${slugify(h.textContent)}-${n++}`;
            h.id = id;
        }
        used.add(h.id);

        const li = document.createElement('li');
        const a = document.createElement('a');
        a.href = `#${h.id}`;
        a.textContent = h.textContent.trim();
        li.appendChild(a);
        list.appendChild(li);
        return a;
    });

    toc.hidden = false;
    document.querySelector('.lesson-layout')?.classList.add('has-toc');

    // Podświetlanie bieżącej sekcji
    const setActive = id => {
        links.forEach(a => a.classList.toggle('active', a.getAttribute('href') === `#${id}`));
    };

    const observer = new IntersectionObserver(entries => {
        const visible = entries.filter(e => e.isIntersecting);
        if (visible.length) setActive(visible[0].target.id);
    }, { rootMargin: '-90px 0px -65% 0px' });

    headings.forEach(h => observer.observe(h));
})();
