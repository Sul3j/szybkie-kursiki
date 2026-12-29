"""Tytuły, opisy i dane strukturalne (schema.org) stron.

COURSE_SEO[slug kursu] = (tytuł strony, nazwa kursu w tytułach lekcji). Kurs bez wpisu dostaje tytuł z nazwy.
Opis lekcji powstaje z pierwszego akapitu treści, więc nowe lekcje mają go od razu.
"""
import html as html_lib
import json
import re

from django.conf import settings
from django.templatetags.static import static
from django.utils.safestring import mark_safe

SITE_NAME = 'Szybkie Kursiki'
AUTHOR = 'Szymon Sulejczak'
DESC_LIMIT = 158

COURSE_SEO = {
    'kurs-html': ('Kurs HTML od podstaw za darmo', 'Kurs HTML'),
    'kurs-css': ('Kurs CSS od podstaw: Flexbox, Grid, animacje', 'Kurs CSS'),
    'podstawy-python': ('Kurs Python od podstaw za darmo', 'Kurs Python'),
    'bazy-danych': ('Kurs SQL i MySQL od podstaw za darmo', 'Kurs SQL i MySQL'),
    'kurs-javascript': ('Kurs JavaScript od podstaw za darmo', 'Kurs JavaScript'),
    'kurs-php': ('Kurs PHP od podstaw: formularze, sesje, MySQL', 'Kurs PHP'),
    'programowanie-obiektowe-c': ('Kurs C++ od podstaw do programowania obiektowego', 'Kurs C++'),
    'podstawy-programowania-c': ('Kurs C# od podstaw za darmo', 'Kurs C#'),
    'django': ('Kurs Django: aplikacje webowe w Pythonie', 'Kurs Django'),
    'sztuczna-inteligencja': ('Sztuczna inteligencja: podstawy, kurs online', 'Kurs AI'),
    'podstawy-informatyki': ('Podstawy informatyki: jak działa komputer', 'Podstawy informatyki'),
    'programowanie-obiektowe-python': ('Programowanie obiektowe w Pythonie: kurs', 'Kurs OOP w Pythonie'),
    'docker': ('Kurs Docker od podstaw: obrazy, sieci, Compose', 'Kurs Docker'),
    'git-i-github': ('Kurs Git i GitHub od podstaw za darmo', 'Kurs Git'),
    'inf-02': ('Egzamin INF.02: kurs, sieci i próbne arkusze', 'INF.02'),
    'inf-03': ('Egzamin INF.03: kurs i zadania z arkuszy', 'INF.03'),
    'linux': ('Kurs Linux: terminal od podstaw', 'Kurs Linux'),
    'algorytmika': ('Matura z informatyki: algorytmy w Pythonie i C++', 'Matura z informatyki'),
}


def absolute(path):
    return path if path.startswith('http') else settings.SITE_URL + path


def page_title(text):
    """Tytuł z nazwą serwisu, o ile całość mieści się w wyniku wyszukiwania (ok. 65 znaków)."""
    full = f'{text} | {SITE_NAME}'
    return full if len(full) <= 65 else text


def course_title(course):
    return page_title(COURSE_SEO.get(course.slug, (f'{course.title}: darmowy kurs online', ''))[0])


def course_name(course):
    return COURSE_SEO.get(course.slug, ('', course.title))[1]


def lesson_title(lesson, prefix=''):
    title = f'{prefix}{lesson.title}'
    name = course_name(lesson.course)
    full = f'{title} – {name}'
    if name.lower() not in title.lower() and len(full) <= 70:
        title = full
    return page_title(title)


def shorten(text, limit=DESC_LIMIT):
    text = re.sub(r'\s+', ' ', text or '').strip()
    if len(text) <= limit:
        return text
    cut = text[:limit + 1]
    # najlepiej skończyć na pełnym zdaniu, w ostateczności na słowie
    end = max(cut.rfind('. '), cut.rfind('! '), cut.rfind('? '))
    if end >= limit * 0.55:
        return cut[:end + 1]
    return cut[:limit].rsplit(' ', 1)[0].rstrip(' ,;:–-(') + '…'


def plain(html):
    text = html_lib.unescape(re.sub(r'<[^>]+>', '', html))
    return re.sub(r'\s+', ' ', text).strip()


def description_from_html(html, fallback=''):
    """Pierwsze akapity treści (bez schematów, cytatów i kodu) jako opis strony."""
    clean = re.sub(r'<(figure|blockquote|table|pre)\b.*?</\1>', '', html or '', flags=re.DOTALL)
    text = ''
    for m in re.finditer(r'<p>(.*?)</p>', clean, re.DOTALL):
        part = plain(m.group(1))
        if len(part) < 25:
            continue
        text = f'{text} {part}'.strip()
        if len(text) >= 110:
            break
    text = text.rstrip(':')
    return shorten(text if len(text) >= 50 else f'{text} {fallback}')


# --- schema.org -------------------------------------------------------------

def _org():
    return {
        '@type': 'EducationalOrganization',
        '@id': settings.SITE_URL + '/#organization',
        'name': SITE_NAME,
        'url': settings.SITE_URL + '/',
        'logo': absolute(static('main_app/images/icon-512.png')),
        'email': 'kontakt@szybkie-kursiki.pl',
        'founder': _author(),
        'sameAs': ['https://www.youtube.com/@szybkiekursikipl', 'https://github.com/szybkie-kursiki'],
    }


def _author():
    return {'@type': 'Person', 'name': AUTHOR, 'url': 'https://szymonsulejczak.com/'}


def _breadcrumbs(crumbs):
    return {
        '@type': 'BreadcrumbList',
        'itemListElement': [
            {'@type': 'ListItem', 'position': i, 'name': name, 'item': absolute(url)}
            for i, (name, url) in enumerate(crumbs, 1)
        ],
    }


def json_ld(*items):
    data = json.dumps({'@context': 'https://schema.org', '@graph': list(items)}, ensure_ascii=False)
    data = data.replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026')
    return mark_safe(f'<script type="application/ld+json">{data}</script>')


def home_ld():
    return json_ld(_org(), {
        '@type': 'WebSite', '@id': settings.SITE_URL + '/#website', 'name': SITE_NAME,
        'url': settings.SITE_URL + '/', 'inLanguage': 'pl', 'publisher': {'@id': settings.SITE_URL + '/#organization'},
    })


def catalog_ld(courses, crumbs):
    return json_ld(_breadcrumbs(crumbs), {
        '@type': 'ItemList',
        'itemListElement': [
            {'@type': 'ListItem', 'position': i, 'url': absolute(c.get_absolute_url()), 'name': c.title}
            for i, c in enumerate(courses, 1)
        ],
    })


def course_ld(course, sections, crumbs):
    url = absolute(course.get_absolute_url())
    data = {
        '@type': 'Course', '@id': url + '#course', 'name': course_name(course), 'description': course.short_description,
        'url': url, 'inLanguage': 'pl', 'isAccessibleForFree': True, 'provider': _org(), 'author': _author(),
        'dateModified': course.updated_at.date().isoformat(),
        'offers': {'@type': 'Offer', 'price': 0, 'priceCurrency': 'PLN', 'category': 'Free'},
        'hasCourseInstance': {'@type': 'CourseInstance', 'courseMode': 'Online'},
    }
    if sections and sections[0]['name']:
        data['syllabusSections'] = [{'@type': 'Syllabus', 'name': s['name']} for s in sections]
    return json_ld(_breadcrumbs(crumbs), data)


def lesson_ld(lesson, description, crumbs, kind='Lesson', url=None, name=None):
    course = lesson.course
    return json_ld(_breadcrumbs(crumbs), {
        '@type': 'LearningResource', 'learningResourceType': kind, 'name': name or lesson.title,
        'description': description, 'url': absolute(url or lesson.get_absolute_url()), 'inLanguage': 'pl',
        'isAccessibleForFree': True, 'author': _author(), 'dateModified': lesson.updated_at.isoformat(),
        'isPartOf': {'@type': 'Course', 'name': course_name(course), 'description': course.short_description,
                     'url': absolute(course.get_absolute_url()), 'provider': {'@type': 'EducationalOrganization',
                                                                             'name': SITE_NAME, 'url': settings.SITE_URL + '/'}},
    })


def post_ld(post, crumbs):
    url = absolute(post.get_absolute_url())
    return json_ld(_breadcrumbs(crumbs), {
        '@type': 'BlogPosting', 'headline': post.title, 'description': post.short_description, 'url': url,
        'mainEntityOfPage': url, 'inLanguage': 'pl', 'image': absolute(static('main_app/images/og.png')),
        'datePublished': post.published_date.isoformat(), 'dateModified': post.updated_at.isoformat(),
        'author': {'@type': 'Person', 'name': post.author_name}, 'publisher': _org(),
    })
