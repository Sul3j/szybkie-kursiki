"""Grupy kursów na stronie głównej (sekcja #courses).

Kursy są wymienione po slugach, w kolejności nauki. Aktywny kurs z lekcjami, którego tu nie ma, trafia sam do ostatniej grupy.
"""

GROUPS = [
    {
        'title': 'Programowanie',
        'icon': 'fas fa-code',
        'text': 'Od pierwszej zmiennej do programowania obiektowego. Nie wiesz, od czego zacząć? Zacznij od Pythona.',
        'slugs': ['podstawy-python', 'programowanie-obiektowe-python', 'programowanie-obiektowe-c', 'podstawy-programowania-c'],
    },
    {
        'title': 'Strony i aplikacje WWW',
        'icon': 'fas fa-globe',
        'text': 'HTML, CSS i JavaScript, a potem PHP lub Django, gdy strona ma zapisywać dane i logować użytkowników.',
        'slugs': ['kurs-html', 'kurs-css', 'kurs-javascript', 'kurs-php', 'django'],
    },
    {
        'title': 'Egzamin i matura',
        'featured': True,
        'icon': 'fas fa-graduation-cap',
        'text': 'Zadania w stylu arkuszy egzaminu zawodowego INF.03 i algorytmy wymagane na maturze z informatyki.',
        'slugs': ['inf-03', 'algorytmika'],
    },
    {
        'title': 'Bazy danych i narzędzia',
        'icon': 'fas fa-database',
        'text': 'SQL oraz to, z czym pracuje się na co dzień w IT: Git, Docker, Linux i podstawy uczenia maszynowego.',
        'slugs': ['bazy-danych', 'git-i-github', 'docker', 'linux', 'podstawy-informatyki', 'sztuczna-inteligencja'],
    },
]


def course_groups(courses):
    by_slug = {c.slug: c for c in courses if c.lesson_count}
    groups = []
    for g in GROUPS:
        groups.append({**g, 'courses': [by_slug.pop(s) for s in g['slugs'] if s in by_slug]})
    groups[-1]['courses'] += by_slug.values()
    return [g for g in groups if g['courses']]
