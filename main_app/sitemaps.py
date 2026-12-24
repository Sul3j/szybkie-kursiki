from django.contrib.sitemaps import Sitemap
from django.db.models import Max
from django.urls import reverse

from .models import BlogPost, Course, Lesson, PracticalTask, Quiz


class StaticViewSitemap(Sitemap):
    protocol = "https"

    def items(self):
        return ["home", "courses", "blog_list", "privacy_policy", "contact:form", "contact:terms"]

    def location(self, item):
        return reverse(item)


class CourseSitemap(Sitemap):
    """Tylko aktywne kursy z lekcjami (bez testowych i pustych)."""
    protocol = "https"

    def items(self):
        return Course.objects.filter(is_active=True, lessons__isnull=False).annotate(
            lessons_updated=Max("lessons__updated_at")).order_by("id")

    def lastmod(self, obj):
        return max(obj.updated_at, obj.lessons_updated)


class LessonSitemap(Sitemap):
    protocol = "https"

    def items(self):
        return Lesson.objects.select_related("course").defer("content_markdown").filter(
            course__is_active=True).order_by("course_id", "order")

    def lastmod(self, obj):
        return obj.updated_at


class TaskSitemap(Sitemap):
    protocol = "https"

    def items(self):
        return PracticalTask.objects.select_related("lesson__course").only(
            "id", "lesson__slug", "lesson__updated_at", "lesson__course__slug").filter(
            lesson__course__is_active=True).order_by("lesson__course_id", "lesson__order")

    def location(self, obj):
        return reverse("practical_task_detail", args=[obj.lesson.course.slug, obj.lesson.slug])

    def lastmod(self, obj):
        return obj.lesson.updated_at


class QuizSitemap(Sitemap):
    protocol = "https"

    def items(self):
        return Quiz.objects.select_related("lesson__course").only(
            "id", "updated_at", "lesson__slug", "lesson__course__slug").filter(
            lesson__course__is_active=True).order_by("lesson__course_id", "lesson__order")

    def location(self, obj):
        return reverse("quiz_detail", args=[obj.lesson.course.slug, obj.lesson.slug])

    def lastmod(self, obj):
        return obj.updated_at


class BlogPostSitemap(Sitemap):
    protocol = "https"

    def items(self):
        return BlogPost.objects.filter(is_published=True)

    def lastmod(self, obj):
        return obj.updated_at


sitemaps = {
    "static": StaticViewSitemap,
    "courses": CourseSitemap,
    "lessons": LessonSitemap,
    "tasks": TaskSitemap,
    "quizzes": QuizSitemap,
    "blog": BlogPostSitemap,
}
