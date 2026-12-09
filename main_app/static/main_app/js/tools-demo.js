/*
 * Strona główna, sekcja Narzędzia: slider z animowaną prezentacją każdego narzędzia.
 * Klatki to prawdziwe zrzuty ekranu. Gdy klatka ma data-x/data-y (pozycja przycisku w %),
 * kursor jedzie do przycisku, „klika” i ekran przechodzi do następnej klatki.
 * Gra tylko prezentacja aktywnego slajdu i tylko wtedy, gdy slider jest widoczny. Po pełnym
 * przejściu prezentacji slider sam przechodzi do następnego narzędzia, chyba że kursor jest
 * nad sliderem albo użytkownik sam przełączał slajdy. Przy prefers-reduced-motion nic nie gra
 * samo, ale slajdy i kroki można przełączać.
 */
(function () {
    'use strict';

    const HOLD = 1800;      // ile klatka stoi, zanim kursor ruszy
    const MOVE = 900;       // przejazd kursora (zgodnie z CSS)
    const CLICK = 450;      // kliknięcie, potem zmiana klatki
    const DWELL = 3800;     // klatka bez kliknięcia
    const SLIDE = 600;      // przesunięcie slajdu (zgodnie z CSS)
    const REST = { x: 62, y: 78 };

    const reduceMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    function Demo(card, canPlay, onCycle) {
        const frames = Array.prototype.slice.call(card.querySelectorAll('.tdemo-frame'));
        const steps = Array.prototype.slice.call(card.querySelectorAll('.tdemo-progress button'));
        const cursor = card.querySelector('.tdemo-cursor');
        const ripple = card.querySelector('.tdemo-ripple');
        const num = card.querySelector('.tdemo-num');
        const text = card.querySelector('.tdemo-text');

        let index = 0;
        let timers = [];

        function later(ms, fn) { timers.push(setTimeout(fn, ms)); }
        function clear() { timers.forEach(clearTimeout); timers = []; }
        function stop() { clear(); card.classList.add('is-paused'); }

        function hasClick(i) { return frames[i].dataset.x !== ''; }
        function duration(i) { return hasClick(i) ? HOLD + MOVE + CLICK : DWELL; }

        function placeCursor(x, y, instant) {
            if (!cursor) return;
            if (instant) cursor.classList.add('no-move');
            cursor.style.left = x + '%';
            cursor.style.top = y + '%';
            if (instant) { void cursor.offsetWidth; cursor.classList.remove('no-move'); }
        }

        function show(i, animate) {
            index = i;
            frames.forEach(function (f, k) { f.classList.toggle('is-active', k === i); });
            steps.forEach(function (s, k) {
                s.classList.remove('is-active');
                s.classList.toggle('is-done', k < i);
                s.setAttribute('aria-current', k === i ? 'step' : 'false');
            });
            const step = steps[i];
            if (step) {
                step.style.setProperty('--dur', duration(i) + 'ms');
                void step.offsetWidth;  // restart animacji paska
                step.classList.add('is-active');
                if (!animate) step.classList.add('is-done');
            }
            if (num) num.textContent = (i + 1) + '/' + frames.length;
            if (text) text.textContent = frames[i].dataset.caption || '';
        }

        function advance() {
            const next = (index + 1) % frames.length;
            if (next === 0) {
                placeCursor(REST.x, REST.y);
                if (onCycle()) return;  // slider przechodzi do następnego narzędzia
            }
            index = next;
            play();
        }

        function play() {
            clear();
            card.classList.remove('is-paused');
            show(index, true);
            const frame = frames[index];
            if (hasClick(index)) {
                later(HOLD, function () { placeCursor(frame.dataset.x, frame.dataset.y); });
                later(HOLD + MOVE, function () {
                    cursor && cursor.classList.add('is-click');
                    if (ripple) {
                        ripple.style.left = frame.dataset.x + '%';
                        ripple.style.top = frame.dataset.y + '%';
                        ripple.classList.remove('is-on');
                        void ripple.offsetWidth;
                        ripple.classList.add('is-on');
                    }
                });
                later(HOLD + MOVE + CLICK, function () {
                    cursor && cursor.classList.remove('is-click');
                    advance();
                });
            } else {
                later(DWELL, advance);
            }
        }

        function reset() {
            clear();
            index = 0;
            cursor && cursor.classList.remove('is-click');
            placeCursor(REST.x, REST.y, true);
            show(0, false);
            card.classList.add('is-paused');
        }

        steps.forEach(function (s, k) {
            s.addEventListener('click', function () {
                index = k;
                placeCursor(REST.x, REST.y);
                if (canPlay()) {
                    play();
                } else {
                    stop();
                    show(k, false);
                }
            });
        });

        if (reduceMotion) card.classList.add('is-static');
        if (frames.length) reset();

        return { play: frames.length ? play : function () {}, stop: stop, reset: frames.length ? reset : function () {} };
    }

    function Slider(root) {
        const track = root.querySelector('.tslider-track');
        const slides = Array.prototype.slice.call(root.querySelectorAll('.tslider-slide'));
        const tabs = Array.prototype.slice.call(root.querySelectorAll('.tslider-tab'));
        const tabList = root.querySelector('.tslider-tabs');
        const dots = Array.prototype.slice.call(root.querySelectorAll('.tslider-dots span'));
        const count = root.querySelector('.tslider-count');
        const viewport = root.querySelector('.tslider-viewport');
        if (!track || !slides.length) return;

        let current = 0;
        let visible = false;
        let hover = false;
        let auto = !reduceMotion;  // samo przewijanie wyłącza się, gdy użytkownik sam przełączy slajd

        function canPlay(i) { return !reduceMotion && visible && !document.hidden && i === current; }

        const demos = slides.map(function (slide, i) {
            return Demo(slide, function () { return canPlay(i); }, function () {
                if (!auto || hover) return false;
                go(current + 1);
                return true;
            });
        });

        function centerTab(tab) {
            if (!tabList || tabList.scrollWidth <= tabList.clientWidth) return;
            const left = tab.offsetLeft - (tabList.clientWidth - tab.offsetWidth) / 2;
            tabList.scrollTo({ left: left, behavior: reduceMotion ? 'auto' : 'smooth' });
        }

        function go(i, byUser) {
            i = (i + slides.length) % slides.length;
            if (byUser) auto = false;
            if (i === current) return;
            const old = current;
            demos[old].stop();
            current = i;

            track.style.transform = 'translateX(' + (-100 * i) + '%)';
            slides.forEach(function (s, k) {
                const on = k === i;
                s.classList.toggle('is-current', on);
                if (on) { s.removeAttribute('aria-hidden'); s.inert = false; }
                else { s.setAttribute('aria-hidden', 'true'); s.inert = true; }
            });
            tabs.forEach(function (t, k) {
                const on = k === i;
                t.classList.toggle('is-active', on);
                t.setAttribute('aria-selected', on ? 'true' : 'false');
                t.tabIndex = on ? 0 : -1;
            });
            dots.forEach(function (d, k) { d.classList.toggle('is-active', k === i); });
            if (count) count.textContent = (i + 1) + ' / ' + slides.length;
            if (tabs[i]) centerTab(tabs[i]);

            setTimeout(function () { if (current !== old) demos[old].reset(); }, SLIDE);
            demos[i].reset();
            if (canPlay(i)) demos[i].play();
        }

        tabs.forEach(function (tab, k) {
            tab.addEventListener('click', function () { go(k, true); });
            tab.addEventListener('keydown', function (e) {
                let to = null;
                if (e.key === 'ArrowRight') to = k + 1;
                else if (e.key === 'ArrowLeft') to = k - 1;
                else if (e.key === 'Home') to = 0;
                else if (e.key === 'End') to = tabs.length - 1;
                if (to === null) return;
                e.preventDefault();
                go(to, true);
                tabs[current].focus();
            });
        });

        root.querySelectorAll('.tslider-arrow').forEach(function (btn) {
            btn.addEventListener('click', function () { go(current + Number(btn.dataset.dir), true); });
        });

        // przesuwanie palcem
        let startX = null;
        let startY = 0;
        viewport.addEventListener('touchstart', function (e) {
            if (e.touches.length !== 1) { startX = null; return; }
            startX = e.touches[0].clientX;
            startY = e.touches[0].clientY;
        }, { passive: true });
        viewport.addEventListener('touchend', function (e) {
            if (startX === null) return;
            const dx = e.changedTouches[0].clientX - startX;
            const dy = e.changedTouches[0].clientY - startY;
            startX = null;
            if (Math.abs(dx) > 50 && Math.abs(dx) > Math.abs(dy) * 1.3) go(current + (dx < 0 ? 1 : -1), true);
        }, { passive: true });

        // kursor nad sliderem albo fokus w środku: prezentacja się zapętla zamiast przejść dalej
        root.addEventListener('mouseenter', function () { hover = true; });
        root.addEventListener('mouseleave', function () { hover = false; });
        root.addEventListener('focusin', function () { hover = true; });
        root.addEventListener('focusout', function (e) { if (!root.contains(e.relatedTarget)) hover = false; });

        function update() {
            if (canPlay(current)) demos[current].play(); else demos[current].stop();
        }

        if (reduceMotion) return;

        if ('IntersectionObserver' in window) {
            new IntersectionObserver(function (entries) {
                entries.forEach(function (entry) { visible = entry.isIntersecting; update(); });
            }, { threshold: 0.35 }).observe(viewport);
        } else {
            visible = true;
            update();
        }

        document.addEventListener('visibilitychange', update);
    }

    function init() {
        document.querySelectorAll('[data-tool-slider]').forEach(function (root) { Slider(root); });
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }
})();
