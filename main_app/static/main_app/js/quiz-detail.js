// Quiz: licznik odpowiedzi i ostrzeżenie o pominiętych pytaniach (bez animacji)
(function () {
    'use strict';

    var form = document.getElementById('quizForm');
    if (!form) return;

    var cards = Array.prototype.slice.call(form.querySelectorAll('[data-question]'));
    var countEl = document.getElementById('answeredCount');
    var fillEl = document.getElementById('answeredFill');
    var total = cards.length;

    function isAnswered(card) {
        return !!card.querySelector('.q-input:checked');
    }

    function update() {
        var answered = cards.filter(isAnswered).length;
        if (countEl) countEl.textContent = answered;
        if (fillEl) fillEl.style.width = (total ? (answered / total) * 100 : 0) + '%';
        cards.forEach(function (card) {
            var ok = isAnswered(card);
            card.classList.toggle('is-answered', ok);
            if (ok) {
                card.classList.remove('is-missing');
                var msg = card.querySelector('.q-missing');
                if (msg) msg.hidden = true;
            }
        });
    }

    form.addEventListener('change', update);
    update();

    form.addEventListener('submit', function (e) {
        var missing = cards.filter(function (card) { return !isAnswered(card); });
        if (!missing.length) return;

        var msg = missing.length === 1
            ? 'Nie odpowiedziałeś na 1 pytanie. Wysłać mimo to? Pominięte pytanie liczy się jako błędne.'
            : 'Nie odpowiedziałeś na ' + missing.length + ' pytań. Wysłać mimo to? Pominięte pytania liczą się jako błędne.';

        if (!window.confirm(msg)) {
            e.preventDefault();
            missing.forEach(function (card) {
                card.classList.add('is-missing');
                var note = card.querySelector('.q-missing');
                if (note) note.hidden = false;
            });
            missing[0].scrollIntoView({ block: 'center' });
            var firstInput = missing[0].querySelector('.q-input');
            if (firstInput) firstInput.focus({ preventScroll: true });
        }
    });
})();
