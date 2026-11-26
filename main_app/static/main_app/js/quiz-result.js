// Wynik quizu: bez animacji, tylko zamiana bloków kodu w pytaniach na zwykły <pre><code>
(function () {
    'use strict';
    document.querySelectorAll('.quiz-page .monaco-code-block').forEach(function (block) {
        if (block.dataset.rendered) return;
        var pre = document.createElement('pre');
        var code = document.createElement('code');
        code.textContent = block.dataset.code || '';
        pre.appendChild(code);
        block.appendChild(pre);
        block.dataset.rendered = '1';
    });
})();
