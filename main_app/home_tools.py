"""Karty narzędzi na stronie głównej (sekcja #tools).

Każde narzędzie ma kilka prawdziwych zrzutów ekranu (static/main_app/images/tools/<slug>-N.webp, 1280×800)
odtwarzanych jak krótka prezentacja: kursor przesuwa się do przycisku `click` (procent szerokości/wysokości
zrzutu) i „klika”, a ekran przechodzi do następnej klatki. Zrzuty i pozycje przycisków robi skrypt
~/tmp-podglad/tools/capture.mjs (scenariusze w spec.json). Po zmianie wyglądu narzędzia zrób zrzuty ponownie.
"""

IMG = 'main_app/images/tools/'


def _frames(slug, steps):
    out = []
    for i, (caption, click) in enumerate(steps, start=1):
        frame = {'src': f'{IMG}{slug}-{i}.webp', 'caption': caption, 'x': '', 'y': ''}
        if click:
            frame['x'], frame['y'] = click
        out.append(frame)
    return out


TOOLS = [
    {
        'slug': 'sql',
        'name': 'SQL Playground',
        'url': 'https://sql-playground.szybkie-kursiki.pl/',
        'host': 'sql-playground.szybkie-kursiki.pl',
        'icon': 'fas fa-database',
        'category': 'Bazy danych',
        'colors': ('#10b981', '#0e9f6e'),
        'headline': 'Prawdziwy MySQL w przeglądarce',
        'text': 'Każdy dostaje własną bazę sklepu internetowego. Piszesz zapytanie, klikasz i od razu widzisz wynik.',
        'features': ['87 zadań sprawdzanych automatycznie', '150 gotowych przykładów do kliknięcia', 'Reset bazy jednym kliknięciem'],
        'cta': 'Otwórz SQL Playground',
        'frames': _frames('sql', [
            ('Piszesz zapytanie i klikasz „Wykonaj”', (57.1, 12.8)),
            ('Wynik z prawdziwej bazy MySQL', (91.6, 11.6)),
            ('Zadania jak na egzaminie INF.03', None),
        ]),
    },
    {
        'slug': 'schema',
        'name': 'Schema Lab',
        'url': 'https://schema-lab.szybkie-kursiki.pl/',
        'host': 'schema-lab.szybkie-kursiki.pl',
        'icon': 'fas fa-project-diagram',
        'category': 'Projektowanie baz',
        'colors': ('#14b8a6', '#0284c7'),
        'headline': 'Narysuj bazę, a SQL napisze się sam',
        'text': 'Przeciągasz tabele i łączysz je relacjami na diagramie ERD. Skrypt CREATE TABLE powstaje na bieżąco.',
        'features': ['Klucze główne i obce bez pisania kodu', 'Kontrola poprawności schematu', 'Eksport gotowego skryptu MySQL'],
        'cta': 'Otwórz Schema Lab',
        'frames': _frames('schema', [
            ('Tabele i relacje na diagramie', (91.3, 10.0)),
            ('Gotowy skrypt SQL do skopiowania', None),
        ]),
    },
    {
        'slug': 'code',
        'name': 'Code Lab',
        'url': 'https://code-lab.szybkie-kursiki.pl/',
        'host': 'code-lab.szybkie-kursiki.pl',
        'icon': 'fas fa-code',
        'category': 'C++, C# i Python',
        'colors': ('#3b82f6', '#0891b2'),
        'headline': 'Kompilujesz i testujesz bez instalowania',
        'text': 'Materiały, przykłady i edytor w jednym oknie. Program uruchamia się w przeglądarce, a testy od razu mówią, czy działa.',
        'features': ['31 tematów w każdym języku', '124 ćwiczenia z testami', 'Podpowiedzi i rozwiązania wzorcowe'],
        'cta': 'Otwórz Code Lab',
        'frames': _frames('code', [
            ('Materiały i kod przykładu', (95.5, 8.4)),
            ('Uruchamiasz i widzisz wynik', (12.5, 48.9)),
            ('Ćwiczenia sprawdzane testami', None),
        ]),
    },
    {
        'slug': 'webacademy',
        'name': 'Web Academy',
        'url': 'https://web-academy.szybkie-kursiki.pl/',
        'host': 'web-academy.szybkie-kursiki.pl',
        'icon': 'fas fa-laptop-code',
        'category': 'JavaScript i PHP',
        'colors': ('#f59e0b', '#f43f5e'),
        'headline': 'JavaScript i PHP od pierwszej linijki',
        'text': 'Kod piszesz obok podglądu strony i konsoli. PHP działa w symulatorze serwera, z formularzami, sesjami i bazą.',
        'features': ['48 lekcji: 26 JS i 22 PHP', '94 zadania z automatycznym sprawdzaniem', 'Piaskownica z podglądem na żywo'],
        'cta': 'Otwórz Web Academy',
        'frames': _frames('webacademy', [
            ('Kurs JS i PHP krok po kroku', (12.5, 27.8)),
            ('Edytor z podglądem strony', (75.9, 24.7)),
            ('Klikasz „Uruchom” i strona działa', None),
        ]),
    },
    {
        'slug': 'alg',
        'name': 'Algorithm Lab',
        'url': 'https://algorithm-lab.szybkie-kursiki.pl/',
        'host': 'algorithm-lab.szybkie-kursiki.pl',
        'icon': 'fas fa-sitemap',
        'category': 'Algorytmika',
        'colors': ('#8b5cf6', '#6366f1'),
        'headline': 'Zobacz, jak algorytm myśli',
        'text': 'Układasz schemat blokowy z klocków i puszczasz go krok po kroku. Widzisz zmienne, wyjście i historię każdego kroku.',
        'features': ['Symulacja krok po kroku', 'Schemat zamieniany na C++, Pythona i pseudokod', 'Zadania z testami i ścieżka nauki'],
        'cta': 'Otwórz Algorithm Lab',
        'frames': _frames('alg', [
            ('Układasz schemat blokowy', (25.9, 12.3)),
            ('Symulacja: zmienne i wyjście na żywo', (79.5, 10.9)),
            ('Schemat zamieniony na kod C++', None),
        ]),
    },
    {
        'slug': 'webdev',
        'name': 'Web Dev Academy',
        'url': 'https://web-dev-academy.szybkie-kursiki.pl/',
        'host': 'web-dev-academy.szybkie-kursiki.pl',
        'icon': 'fab fa-html5',
        'category': 'HTML i CSS',
        'colors': ('#d946ef', '#7c3aed'),
        'headline': 'Pierwsza strona WWW w kilka minut',
        'text': 'HTML i CSS od zera: teoria, zadania i Live Studio, w którym strona zmienia się z każdym znakiem. Na końcu budujesz portfolio.',
        'features': ['31 modułów w ścieżkach HTML i CSS', '115 zadań praktycznych', 'Flexbox, Grid i animacje na żywo'],
        'cta': 'Otwórz Web Dev Academy',
        'frames': _frames('webdev', [
            ('31 modułów HTML i CSS', (11.2, 21.3)),
            ('Piaskownica z podglądem na żywo', None),
            ('Moduły z teorią i Live Studio', None),
        ]),
    },
    {
        'slug': 'inf03',
        'name': 'Egzamin INF.03',
        'url': 'https://inf03.szybkie-kursiki.pl/',
        'host': 'inf03.szybkie-kursiki.pl',
        'icon': 'fas fa-file-pen',
        'category': 'Próbne egzaminy INF.03',
        'colors': ('#059669', '#0e7490'),
        'headline': 'Prawdziwe arkusze bez XAMPP-a',
        'text': 'Otwierasz arkusz CKE i od razu piszesz stronę: edytor, PHP i baza danych działają w przeglądarce. '
                'Uczysz się z podpowiedziami albo zdajesz na czas.',
        'features': ['126 arkuszy praktycznych z lat 2019–2026', '498 zapytań SQL sprawdzanych automatycznie',
                     '560 pytań do części pisemnej'],
        'cta': 'Otwórz Egzamin INF.03',
        'frames': _frames('inf03', [
            ('Piszesz kod i odhaczasz punkty z arkusza', (67.3, 16.0)),
            ('Podgląd strony z PHP i bazą danych', (48.6, 3.6)),
            ('Trener SQL sprawdza zapytanie', None),
        ]),
    },
    {
        'slug': 'netlab',
        'name': 'NetLab',
        'url': 'https://net-lab.szybkie-kursiki.pl/',
        'host': 'net-lab.szybkie-kursiki.pl',
        'icon': 'fas fa-network-wired',
        'category': 'Sieci i egzamin INF.02',
        'colors': ('#0ea5e9', '#0f766e'),
        'headline': 'Zbuduj sieć bez kupowania sprzętu',
        'text': 'Łączysz komputery, przełączniki i rutery, ustawiasz adresy, VLAN-y i Wi-Fi, a potem sprawdzasz pingiem, czy działa. '
                'Gdy coś nie działa, Inspektor wyjaśnia dlaczego.',
        'features': ['9 lekcji krok po kroku', '18 zadań i arkuszy w stylu INF.02 oraz generator nowych',
                     '8 modułów: Linux, Windows Server, montaż i inne'],
        'cta': 'Otwórz NetLab',
        'frames': _frames('netlab', [
            ('Sieć z zadania egzaminacyjnego', (74.0, 2.9)),
            ('Moduły do reszty egzaminu INF.02', (54.1, 8.4)),
            ('Terminal Linux z zadaniem do sprawdzenia', None),
        ]),
    },
]

BYTE_WAR = {
    'slug': 'bytewar',
    'name': 'Byte War',
    'url': 'https://byte-war.szybkie-kursiki.pl/',
    'host': 'byte-war.szybkie-kursiki.pl',
    'icon': 'fas fa-gamepad',
    'category': 'Kampania z informatyki',
    'colors': ('#22d3ee', '#d946ef'),
    'headline': 'Informatyka jako kampania z bossami',
    'text': 'Zakładasz agenta i przechodzisz misje: od sprzętu i sieci po HTML, bazy danych i algorytmy. '
            'Każda misja to lekcje, mini-gry i walka z bossem na koniec.',
    'features': ['15 misji w 6 sektorach', '300 gwiazdek i 48 naklejek do zdobycia', 'Postępy zapisują się w przeglądarce'],
    'cta': 'Zagraj w Byte War',
    'frames': _frames('bytewar', [
        ('Zakładasz agenta', (62.3, 73.2)),
        ('Wybierasz misję na arenie', (9.8, 40.4)),
        ('Lekcje, gry i boss na końcu', None),
    ]),
}
