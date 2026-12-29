"""Podział spisu lekcji na działy (strona /course/<slug>/lessons/).

SECTIONS[slug kursu] = lista (slug pierwszej lekcji działu, nazwa działu). Dział trwa do pierwszej lekcji następnego działu.
Kurs bez wpisu (albo z nieznanym slugiem pierwszej lekcji) ma spis bez działów. Po zmianie slugów lekcji popraw ten plik.
"""
from .tool_links import links_for

SECTIONS = {
    'kurs-html': [
        ('wprowadzenie', 'Pierwsze kroki'),
        ('tekst-i-odsylacze', 'Treść strony'),
        ('struktura-strony-internetowej', 'Struktura, formularze i multimedia'),
        ('projekt-koncowy', 'Projekt'),
    ],
    'kurs-css': [
        ('wprowadzenie', 'Podstawy CSS'),
        ('model-pudelkowy', 'Pudełka i pozycjonowanie'),
        ('flexbox', 'Układ strony'),
        ('animacje-i-przejscia', 'Efekty i dobre praktyki'),
        ('projekt-koncowy', 'Projekt'),
    ],
    'podstawy-python': [
        ('kody-do-lekcji', 'Pierwsze kroki'),
        ('funkcje-wbudowane', 'Sterowanie programem'),
        ('ciagi-znakow', 'Teksty i kolekcje'),
        ('funkcje', 'Funkcje, wyjątki i pliki'),
        ('projekt-koncowy', 'Projekt'),
    ],
    'bazy-danych': [
        ('wprowadzenie', 'Podstawy i projektowanie'),
        ('zapytania-wybierajace-dql', 'Zapytania SELECT'),
        ('polecenia-ddl', 'Tworzenie i zmiana danych'),
        ('administrowanie', 'Administracja i bezpieczeństwo'),
        ('procedury-i-funkcje-skladowane', 'Programowanie w SQL'),
        ('projekt-koncowy', 'Projekt'),
    ],
    'kurs-javascript': [
        ('wprowadzenie', 'Podstawy'),
        ('instrukcje-warunkowe', 'Warunki, pętle i funkcje'),
        ('ciagi-znakow', 'Teksty, tablice i obiekty'),
        ('obiekt-window-i-document', 'Strona i DOM'),
        ('projekt-koncowy', 'Projekt'),
    ],
    'kurs-php': [
        ('wprowadzenie', 'Podstawy'),
        ('instrukcje-warunkowe', 'Warunki, pętle, tablice i funkcje'),
        ('obsluga-plikow', 'Pliki, formularze i sesje'),
        ('bazy-danych-w-php', 'Bazy danych i jakość kodu'),
        ('projekt-koncowy', 'Projekt'),
    ],
    'programowanie-obiektowe-c': [
        ('podstawowe-elementy-jezyka-c', 'Podstawy'),
        ('funkcje', 'Funkcje'),
        ('tablice-statyczne', 'Tablice, napisy i biblioteka'),
        ('typ-wyliczeniowy', 'Typy złożone'),
        ('zmienne-wskaznikowe', 'Wskaźniki i pamięć'),
        ('klasy-i-obiekty', 'Programowanie obiektowe'),
        ('projekt-koncowy', 'Projekt'),
    ],
    'podstawy-programowania-c': [
        ('wprowadzenie-do-jezyka-c', 'Podstawy'),
        ('metody-tworzenie-i-wywolywanie', 'Metody'),
        ('tablice-w-jezyku-c', 'Tablice i kolekcje'),
        ('typy-lancuchowe', 'Teksty i znaki'),
        ('struktury-i-typy-wyliczeniowe', 'Typy i pamięć'),
        ('klasy', 'Programowanie obiektowe'),
        ('projekt-koncowy', 'Projekt'),
    ],
    'algorytmika': [
        ('algorytm-i-schemat-blokowy', 'Podstawy'),
        ('liczby-pierwsze-i-dzielniki', 'Algorytmy na liczbach'),
        ('rekurencja', 'Rekurencja, wyszukiwanie i sortowanie'),
        ('algorytmy-na-tekstach', 'Teksty i szyfry'),
        ('podciagi-i-programowanie-dynamiczne', 'Zakres rozszerzony'),
    ],
    'inf-03': [
        ('gimp-modyfikacja-grafiki-rastrowej', 'Grafika'),
        ('mysql-tworzenie-struktury-bazy-danych', 'Bazy danych MySQL'),
        ('html-szkielet-strony-i-semantyka-html', 'HTML i CSS'),
        ('javascript-dom-pobieranie-i-zmiana-elementow', 'JavaScript'),
        ('php-polaczenie-z-baza-i-select', 'PHP'),
        ('mysql-najtrudniejsze-zadania-egzaminacyjne', 'Najtrudniejsze zadania egzaminacyjne'),
    ],
    'django': [
        ('wprowadzenie', 'Start'),
        ('modele-i-baza-danych', 'Dane i formularze'),
        ('autoryzacja-i-uwierzytelnianie', 'Użytkownicy, widoki i testy'),
        ('api-i-django-rest-framework', 'API i wdrożenie'),
    ],
    'git-i-github': [
        ('wprowadzenie-do-git', 'Podstawy'),
        ('branches-galezie-w-git', 'Gałęzie i GitHub'),
        ('historia-i-cofanie-zmian-w-git', 'Historia i narzędzia'),
        ('github-wspolpraca', 'Współpraca'),
    ],
    'inf-02': [
        ('egzamin-inf-02', 'Egzamin'),
        ('podzespoly-i-montaz-komputera', 'Sprzęt i kosztorys'),
        ('okablowanie-sieciowe', 'Okablowanie i adresacja'),
        ('przelacznik-i-siec-lan', 'Urządzenia i usługi sieciowe'),
        ('windows-stacja-robocza', 'Windows i Linux'),
        ('powtorka-czesc-pisemna', 'Powtórka i próbny egzamin'),
    ],
}


def lesson_toc(course, lessons):
    """Spis lekcji: lista działów [{name, number, lessons: [{n, lesson, has_quiz, has_task, tools, is_project}]}].

    Bez działów zwraca jeden dział z name=None. Numeracja lekcji jest ciągła przez cały kurs.
    """
    rows = []
    for n, lesson in enumerate(lessons, 1):
        tools = [t['name'] for t in links_for(course.slug, lesson.slug)]
        rows.append({
            'n': n,
            'lesson': lesson,
            'has_quiz': hasattr(lesson, 'quiz'),
            'has_task': hasattr(lesson, 'practicaltask'),
            'tools': tools,
            'is_project': lesson.slug == 'projekt-koncowy',
        })
    starts = dict(SECTIONS.get(course.slug, []))
    if not rows or rows[0]['lesson'].slug not in starts:
        return [{'name': None, 'number': None, 'lessons': rows}]
    sections = []
    for row in rows:
        name = starts.get(row['lesson'].slug)
        if name:
            sections.append({'name': name, 'number': len(sections) + 1, 'lessons': []})
        sections[-1]['lessons'].append(row)
    for s in sections:
        s['first'] = s['lessons'][0]['n']
        s['last'] = s['lessons'][-1]['n']
    return sections
