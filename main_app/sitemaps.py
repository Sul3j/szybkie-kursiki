from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from .models import BlogPost, Course, LearningPath, Lesson


class StaticViewSitemap(Sitemap):
    protocol = "https"
    changefreq = "weekly"

    def items(self):
        return ["home", "courses", "learning_paths", "privacy_policy"]

    def location(self, item):
        return reverse(item)

    def priority(self, item):
        return {"home": 1.0, "courses": 0.9, "learning_paths": 0.9}.get(item, 0.3)


class CourseSitemap(Sitemap):
    protocol = "https"
    changefreq = "weekly"
    priority = 0.8

    def items(self):
        return Course.objects.all()

    def lastmod(self, obj):
        return obj.updated_at


class LessonSitemap(Sitemap):
    protocol = "https"
    changefreq = "monthly"
    priority = 0.6

    def items(self):
        return Lesson.objects.select_related("course").all()

    def lastmod(self, obj):
        return obj.updated_at


class BlogPostSitemap(Sitemap):
    protocol = "https"
    changefreq = "monthly"
    priority = 0.5

    def items(self):
        return BlogPost.objects.filter(is_published=True)

    def lastmod(self, obj):
        return obj.updated_at


class LearningPathSitemap(Sitemap):
    protocol = "https"
    changefreq = "monthly"
    priority = 0.8

    def items(self):
        return LearningPath.objects.filter(is_active=True)

    def lastmod(self, obj):
        return obj.updated_at


sitemaps = {
    "static": StaticViewSitemap,
    "courses": CourseSitemap,
    "paths": LearningPathSitemap,
    "lessons": LessonSitemap,
    "blog": BlogPostSitemap,
}
