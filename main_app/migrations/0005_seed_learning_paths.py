"""Startowe ścieżki nauki. Kroki z kursami, których nie ma w bazie, są pomijane."""
from django.db import migrations

K = 'https://{}.szybkie-kursiki.pl'

PATHS = [
    {
        'slug': 'frontend-od-zera', 'title': 'Frontend od zera', 'icon': 'fab fa-html5', 'level': 'beginner',
        'short': 'Od pierwszego znacznika HTML do interaktywnej strony w JavaScript.',
        'desc': 'Dla osób, które nigdy nie pisały kodu. Najpierw budujesz strukturę strony w HTML, potem '
                'ją stylujesz w CSS, a na końcu ożywiasz JavaScriptem. Po każdym kursie ćwiczysz '
                'w interaktywnej aplikacji z automatycznym sprawdzaniem zadań.',
        'steps': [
            ('kurs-html', None, 'Struktura strony: znaczniki, linki, obrazy, tabele i formularze.'),
            (None, ('Kurs wideo: HTML i CSS', 'https://www.youtube.com/playlist?list=PLI7XMLWv0QLcLTDL-plmKfismwwuFhxQ1', 'fab fa-youtube'), 'Ten sam materiał w formie wideo, jeśli wolisz oglądać.'),
            ('kurs-css', None, 'Kolory, typografia, model pudełkowy, Flexbox, Grid i responsywność.'),
            (None, ('Web Dev Academy', K.format('web-dev-academy'), 'fas fa-palette'), 'Ponad 100 zadań HTML i CSS z podglądem na żywo. Utrwal oba kursy.'),
            ('kurs-javascript', None, 'Zmienne, funkcje, DOM i zdarzenia: strona zaczyna reagować na użytkownika.'),
            (None, ('Web Academy', K.format('web-academy'), 'fas fa-laptop-code'), 'Zadania z JavaScriptu z automatycznym sprawdzaniem.'),
        ],
    },
    {
        'slug': 'egzamin-inf-03', 'title': 'Egzamin INF.03', 'icon': 'fas fa-certificate', 'level': 'exam',
        'short': 'Wszystko, czego potrzebujesz do kwalifikacji INF.03: strony, bazy danych i PHP.',
        'desc': 'Ścieżka dla uczniów technikum informatycznego i programistycznego. Przechodzisz kolejno '
                'przez front-end, SQL i PHP, ćwiczysz zapytania na prawdziwej bazie, a na końcu '
                'rozwiązujesz zadania w formacie egzaminacyjnym.',
        'steps': [
            ('kurs-html', None, 'Część egzaminu z tworzenia stron: semantyczny HTML i formularze.'),
            ('kurs-css', None, 'Stylowanie strony według arkusza egzaminacyjnego.'),
            ('kurs-javascript', None, 'Skrypty po stronie klienta: obsługa formularzy i zdarzeń.'),
            ('bazy-danych', None, 'Projektowanie tabel, relacje i zapytania SQL.'),
            (None, ('Schema Lab', K.format('schema-lab'), 'fas fa-project-diagram'), 'Narysuj diagram ERD i wygeneruj z niego kod SQL.'),
            (None, ('SQL Playground', K.format('sql-playground'), 'fas fa-database'), 'Ćwicz SELECT, JOIN i GROUP BY na bazie z 12 tabelami.'),
            ('kurs-php', None, 'PHP i połączenie z MySQL: wyświetlanie danych z bazy na stronie.'),
            (None, ('Web Academy', K.format('web-academy'), 'fas fa-laptop-code'), 'Zadania z PHP w symulatorze serwera, bez instalowania XAMPP.'),
            ('inf-03', None, 'Zadania w formacie egzaminacyjnym, krok po kroku.'),
            (None, ('Kurs wideo: INF.03 przygotowanie', 'https://www.youtube.com/playlist?list=PLI7XMLWv0QLdwxiNYlyJY9X-3JfgGquQa', 'fab fa-youtube'), 'Rozwiązania arkuszy na wideo przed samym egzaminem.'),
        ],
    },
    {
        'slug': 'python-od-podstaw', 'title': 'Python: od podstaw do aplikacji', 'icon': 'fab fa-python', 'level': 'beginner',
        'short': 'Myślenie algorytmiczne, Python, programowanie obiektowe i własna aplikacja webowa.',
        'desc': 'Zaczynasz od algorytmów na schematach blokowych, potem uczysz się Pythona, '
                'programowania obiektowego, a na końcu budujesz aplikację w Django '
                'albo skręcasz w stronę sztucznej inteligencji.',
        'steps': [
            (None, ('Algorithm Lab', K.format('algorithm-lab'), 'fas fa-sitemap'), 'Schematy blokowe i symulacja krok po kroku: naucz się myśleć jak programista.'),
            ('podstawy-python', None, 'Składnia, warunki, pętle, funkcje i listy.'),
            ('programowanie-obiektowe-python', None, 'Klasy, obiekty, dziedziczenie i hermetyzacja.'),
            ('django', None, 'Własna aplikacja webowa: modele, widoki, szablony i panel admina.'),
            ('sztuczna-inteligencja', None, 'Na deser: wprowadzenie do AI i uczenia maszynowego w Pythonie.'),
        ],
    },
    {
        'slug': 'narzedzia-programisty', 'title': 'Warsztat programisty', 'icon': 'fas fa-terminal', 'level': 'intermediate',
        'short': 'Terminal, Git i Docker: narzędzia, których używa każdy zespół.',
        'desc': 'Programowanie to nie tylko kod. Ta ścieżka uczy pracy w terminalu Linuksa, '
                'kontroli wersji w Git i GitHubie oraz uruchamiania aplikacji w kontenerach Dockera.',
        'steps': [
            ('linux', None, 'Terminal, system plików, uprawnienia i podstawowe polecenia.'),
            ('git-i-github', None, 'Commity, gałęzie, pull requesty i praca zespołowa.'),
            ('docker', None, 'Obrazy, kontenery i Docker Compose: aplikacja działa wszędzie tak samo.'),
        ],
    },
    {
        'slug': 'programowanie-cpp-csharp', 'title': 'Programowanie w C# i C++', 'icon': 'fas fa-code', 'level': 'beginner',
        'short': 'Podstawy informatyki, C# i obiektowy C++ w wersji szkolnej.',
        'desc': 'Ścieżka pod przedmioty zawodowe w technikum. Zaczynasz od tego, jak działa komputer, '
                'uczysz się programować w C#, a następnie przechodzisz do programowania obiektowego w C++.',
        'steps': [
            ('podstawy-informatyki', None, 'Jak działa komputer: systemy liczbowe, sprzęt, pamięć.'),
            (None, ('Byte War', K.format('byte-war'), 'fas fa-gamepad'), 'Utrwal podstawy informatyki w grze: misje, bossowie i mini-gry.'),
            ('podstawy-programowania-c', None, 'Zmienne, typy, pętle, tablice i metody w C#.'),
            ('programowanie-obiektowe-c', None, 'Klasy, konstruktory, dziedziczenie i polimorfizm w C++.'),
            (None, ('Code Lab', K.format('code-lab'), 'fas fa-code'), 'Zadania z testami i piaskownica w C++, C# i Pythonie.'),
        ],
    },
]


def seed(apps, schema_editor):
    Course = apps.get_model('main_app', 'Course')
    LearningPath = apps.get_model('main_app', 'LearningPath')
    PathStep = apps.get_model('main_app', 'PathStep')
    courses = {c.slug: c for c in Course.objects.all()}
    for i, data in enumerate(PATHS, start=1):
        if LearningPath.objects.filter(slug=data['slug']).exists():
            continue
        path = LearningPath.objects.create(
            slug=data['slug'], title=data['title'], icon=data['icon'], level=data['level'],
            short_description=data['short'], description=data['desc'], order=i,
        )
        n = 0
        for course_slug, ext, note in data['steps']:
            if course_slug and course_slug not in courses:
                continue
            n += 1
            if course_slug:
                PathStep.objects.create(path=path, order=n, course=courses[course_slug], note=note)
            else:
                title, url, icon = ext
                PathStep.objects.create(path=path, order=n, external_title=title,
                                        external_url=url, external_icon=icon, note=note)


def unseed(apps, schema_editor):
    apps.get_model('main_app', 'LearningPath').objects.filter(slug__in=[p['slug'] for p in PATHS]).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('main_app', '0004_learning_paths'),
    ]

    operations = [
        migrations.RunPython(seed, unseed),
    ]
