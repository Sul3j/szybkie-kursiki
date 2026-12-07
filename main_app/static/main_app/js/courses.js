document.addEventListener('DOMContentLoaded', function () {
    const searchInput = document.getElementById('searchInput');
    const searchClear = document.getElementById('searchClear');
    const chips = Array.from(document.querySelectorAll('.catalog-chip'));
    const items = Array.from(document.querySelectorAll('.catalog-item'));
    const resultsLabel = document.getElementById('filterResults');
    const emptyBox = document.getElementById('catalogEmpty');
    const resetBtn = document.getElementById('catalogReset');
    const toolbar = document.getElementById('catalogToolbar');
    const page = document.querySelector('.catalog');

    if (!searchInput || items.length === 0) return;

    // "jezyk" znajduje "język", "bazy" znajduje "Bazy" itd.
    const normalize = s => s.toLowerCase()
        .normalize('NFD').replace(/[̀-ͯ]/g, '')
        .replace(/ł/g, 'l');

    const index = items.map(item => ({
        el: item,
        text: normalize(item.dataset.search + ' ' + item.dataset.tags),
        tags: item.dataset.tags.split(/\s+/).filter(Boolean),
    }));

    function coursesWord(n) {
        if (n === 1) return 'kurs';
        const d = n % 10, h = n % 100;
        return (d >= 2 && d <= 4 && (h < 12 || h > 14)) ? 'kursy' : 'kursów';
    }

    function activeFilter() {
        const chip = chips.find(c => c.classList.contains('is-active'));
        return chip ? chip.dataset.filter : 'all';
    }

    function setFilter(value) {
        if (!chips.some(c => c.dataset.filter === value)) value = 'all';
        chips.forEach(c => {
            const on = c.dataset.filter === value;
            c.classList.toggle('is-active', on);
            c.setAttribute('aria-pressed', on ? 'true' : 'false');
        });
    }

    function syncUrl() {
        const params = new URLSearchParams(window.location.search);
        const q = searchInput.value.trim();
        const tag = activeFilter();
        q ? params.set('q', q) : params.delete('q');
        tag !== 'all' ? params.set('kategoria', tag) : params.delete('kategoria');
        const qs = params.toString();
        history.replaceState(null, '', window.location.pathname + (qs ? '?' + qs : ''));
    }

    function apply() {
        const words = normalize(searchInput.value.trim()).split(/\s+/).filter(Boolean);
        const tag = activeFilter();
        searchClear.hidden = words.length === 0;

        let visible = 0;
        index.forEach(entry => {
            const show = (tag === 'all' || entry.tags.includes(tag)) &&
                words.every(w => entry.text.includes(w));
            entry.el.hidden = !show;
            if (show) visible++;
        });

        const filtered = words.length > 0 || tag !== 'all';
        resultsLabel.textContent = filtered
            ? `Znaleziono: ${visible} ${coursesWord(visible)}`
            : `${visible} ${coursesWord(visible)}`;
        emptyBox.hidden = visible !== 0;
        syncUrl();
    }

    searchInput.addEventListener('input', apply);
    searchInput.addEventListener('keydown', e => {
        if (e.key === 'Escape') {
            searchInput.value = '';
            apply();
        }
    });

    searchClear.addEventListener('click', () => {
        searchInput.value = '';
        apply();
        searchInput.focus();
    });

    chips.forEach(chip => chip.addEventListener('click', () => {
        setFilter(chip.dataset.filter);
        apply();
    }));

    if (resetBtn) {
        resetBtn.addEventListener('click', () => {
            searchInput.value = '';
            setFilter('all');
            apply();
        });
    }

    // "/" ustawia kursor w wyszukiwarce
    document.addEventListener('keydown', e => {
        if (e.key !== '/' || e.ctrlKey || e.metaKey || e.altKey) return;
        const t = e.target;
        if (t.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName)) return;
        e.preventDefault();
        searchInput.focus();
    });

    // pasek filtrów przykleja się tuż pod stałym menu
    const header = document.querySelector('.header');
    function updateHeaderOffset() {
        if (header && page) page.style.setProperty('--cat-header-h', header.offsetHeight + 'px');
    }
    updateHeaderOffset();
    window.addEventListener('resize', updateHeaderOffset);

    if (toolbar && 'IntersectionObserver' in window) {
        const sentinel = document.createElement('div');
        toolbar.before(sentinel);
        new IntersectionObserver(([entry]) => {
            toolbar.classList.toggle('is-stuck', !entry.isIntersecting && entry.boundingClientRect.top < window.innerHeight / 2);
            updateHeaderOffset();
        }, { rootMargin: `-${(header ? header.offsetHeight : 72) + 1}px 0px 0px 0px` }).observe(sentinel);
    }

    // stan z adresu: /courses/?kategoria=python&q=pętle
    const params = new URLSearchParams(window.location.search);
    if (params.get('q')) searchInput.value = params.get('q');
    if (params.get('kategoria')) setFilter(params.get('kategoria'));
    apply();
});
