// Licznik znaków w formularzu kontaktowym. Bez skryptu zostaje napis „Najwyżej 3000 znaków”.
(() => {
    const count = document.getElementById('id_body_count');
    const body = document.getElementById('id_body');
    if (!count || !body) return;
    const max = Number(count.dataset.max);
    const update = () => {
        count.textContent = `${body.value.length} / ${max}`;
        count.classList.toggle('is-full', body.value.length >= max);
    };
    body.addEventListener('input', update);
    window.addEventListener('pageshow', update); // przeglądarka mogła przywrócić wpisany tekst
    update();
})();
