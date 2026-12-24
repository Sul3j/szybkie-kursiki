from urllib.parse import urlsplit

from django.urls import Resolver404, resolve

from main_app.models import Lesson

LESSON_VIEWS = {"lesson_detail", "quiz_detail", "practical_task_detail"}


def lesson_page(value):
    """(ścieżka, tytuł) dla adresu istniejącej lekcji w tym serwisie, w każdym innym przypadku ("", "")."""
    value = value or ""
    if not value.startswith("/") or value.startswith("//") or "\\" in value or len(value) > 300 or not value.isprintable():
        return "", ""
    try:
        path = urlsplit(value).path
        match = resolve(path)
    except (ValueError, Resolver404):
        return "", ""
    if match.url_name not in LESSON_VIEWS:
        return "", ""
    lesson = Lesson.objects.filter(
        course__slug=match.kwargs["course_slug"], slug=match.kwargs["lesson_slug"], course__is_active=True,
    ).select_related("course").only("title", "slug", "course__title", "course__slug").first()
    return (path, f"{lesson.title} ({lesson.course.title})") if lesson else ("", "")
