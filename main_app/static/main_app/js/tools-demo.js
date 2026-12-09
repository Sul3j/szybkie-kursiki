/*
 * Strona główna, sekcja Narzędzia: animowana prezentacja każdego narzędzia.
 * Klatki to prawdziwe zrzuty ekranu. Gdy klatka ma data-x/data-y (pozycja przycisku w %),
 * kursor jedzie do przycisku, „klika” i ekran przechodzi do następnej klatki.
 * Prezentacja gra tylko wtedy, gdy karta jest widoczna; przy prefers-reduced-motion
 * nie gra sama, ale kroki można przełączać paskiem postępu.
 */
(function () {
    'use strict';

    const HOLD = 1800;      // ile klatka stoi, zanim kursor ruszy
    const MOVE = 900;       // przejazd kursora (zgodnie z CSS)
    const CLICK = 450;      // kliknięcie, potem zmiana klatki
    const DWELL = 3800;     // klatka bez kliknięcia
    const REST = { x: 62, y: 78 };
    const ZOOM_OUT = 900;   // po zmianie klatki ekran oddala się po tym czasie

    const reduceMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    function Demo(card) {
        const frames = Array.prototype.slice.call(card.querySelectorAll('.tdemo-frame'));
        const steps = Array.prototype.slice.call(card.querySelectorAll('.tdemo-progress button'));
        const cursor = card.querySelector('.tdemo-cursor');
        const stage = card.querySelector('.tdemo-stage');
        const ripple = card.querySelector('.tdemo-ripple');
        const num = card.querySelector('.tdemo-num');
        const text = card.querySelector('.tdemo-text');
        if (!frames.length) return;

        let index = 0;
        let timers = [];
        let visible = false;

        function later(ms, fn) { timers.push(setTimeout(fn, ms)); }
        function stop() { timers.forEach(clearTimeout); timers = []; card.classList.add('is-paused'); }

        function hasClick(i) { return frames[i].dataset.x !== ''; }
        function duration(i) { return hasClick(i) ? HOLD + MOVE + CLICK : DWELL; }

        function placeCursor(x, y, instant) {
            if (!cursor) return;
            if (instant) cursor.classList.add('no-move');
            cursor.style.left = x + '%';
            cursor.style.top = y + '%';
            if (instant) { void cursor.offsetWidth; cursor.classList.remove('no-move'); }
        }

        // przybliżenie ekranu wokół klikanego przycisku (jak w filmach demonstracyjnych)
        function zoom(x, y) {
            if (!stage) return;
            stage.style.transformOrigin = x + '% ' + y + '%';
            stage.classList.add('is-zoom');
        }
        function unzoom() { stage && stage.classList.remove('is-zoom'); }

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

        function play() {
            timers.forEach(clearTimeout);
            timers = [];
            card.classList.remove('is-paused');
            show(index, true);
            const frame = frames[index];
            later(ZOOM_OUT, unzoom);  // nowy ekran: najpierw widać wynik z bliska, potem całość
            if (hasClick(index)) {
                later(HOLD, function () { placeCursor(frame.dataset.x, frame.dataset.y); zoom(frame.dataset.x, frame.dataset.y); });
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
                    index = (index + 1) % frames.length;
                    play();
                });
            } else {
                later(DWELL, function () {
                    index = (index + 1) % frames.length;
                    if (index === 0) { placeCursor(REST.x, REST.y); unzoom(); }
                    play();
                });
            }
        }

        placeCursor(REST.x, REST.y, true);
        show(0, false);

        steps.forEach(function (s, k) {
            s.addEventListener('click', function () {
                index = k;
                unzoom();
                placeCursor(REST.x, REST.y);
                if (reduceMotion || !visible) {
                    stop();
                    show(k, false);
                } else {
                    play();
                }
            });
        });

        if (reduceMotion) {
            card.classList.add('is-static');
            return;
        }

        if ('IntersectionObserver' in window) {
            new IntersectionObserver(function (entries) {
                entries.forEach(function (entry) {
                    visible = entry.isIntersecting;
                    if (visible && !document.hidden) play(); else stop();
                });
            }, { threshold: 0.45 }).observe(card);
        } else {
            visible = true;
            play();
        }

        document.addEventListener('visibilitychange', function () {
            if (document.hidden) stop(); else if (visible) play();
        });
    }

    function init() {
        document.querySelectorAll('[data-tool-demo]').forEach(function (card) { Demo(card); });
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }
})();
