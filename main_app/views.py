import json
import os
import logging

from django.conf import settings
from django.shortcuts import render, get_object_or_404, redirect
from django.urls import reverse
from django.core.cache import cache
from django.http import Http404, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils.text import slugify
from django.db.models import Count, Q
from .models import Course, Tag, Lesson, Quiz, Question, Answer, PracticalTask, BlogPost, VideoPlaylist, Project
from .tool_links import links_for
from .course_sections import lesson_toc
from contact.forms import ContactForm
from .home_tools import TOOLS, BYTE_WAR
from .home_courses import course_groups
from .code_render import render_code_blocks
from . import seo

logger = logging.getLogger(__name__)


def crumbs(*items):
    """Okruszki: [(nazwa, adres)], zawsze od strony głównej."""
    return [('Strona główna', reverse('home')), *items]


def course_crumbs(course, *items):
    return crumbs(('Kursy', reverse('courses')), (course.title, course.get_absolute_url()), *items)


def _active_courses():
    """Aktywne kursy z liczbą lekcji: najpierw gotowe, puste na końcu."""
    found = list(Course.objects.filter(is_active=True).annotate(
        lesson_count=Count('lessons')).prefetch_related('tags'))
    for course in found:
        course.lesson_word = plural_pl(course.lesson_count, 'lekcja', 'lekcje', 'lekcji')
    return sorted(found, key=lambda c: c.lesson_count == 0)


def home(request):
    video_playlists = VideoPlaylist.objects.filter(
        is_active=True
    ).only('id', 'title', 'youtube_playlist_url', 'thumbnail', 'description', 'order').order_by('order', '-created_at')[:6]

    projects = Project.objects.filter(
        is_active=True
    ).order_by('order', '-created_at')[:6]

    # Liczby w hero (z pamięcią podręczną na godzinę)
    total_courses = cache.get('stats_total_courses')
    if total_courses is None:
        total_courses = Course.objects.filter(is_active=True).count()
        cache.set('stats_total_courses', total_courses, 3600)  # Cache for 1 hour

    total_lessons = cache.get('stats_total_lessons')
    if total_lessons is None:
        total_lessons = Lesson.objects.filter(course__is_active=True).count()
        cache.set('stats_total_lessons', total_lessons, 3600)

    total_quizzes = cache.get('stats_total_quizzes')
    if total_quizzes is None:
        total_quizzes = Quiz.objects.filter(lesson__course__is_active=True).count()
        cache.set('stats_total_quizzes', total_quizzes, 3600)

    return render(request, 'main_app/index.html', {
        'tools': TOOLS + [BYTE_WAR],
        'contact_form': ContactForm(),
        'contact_retention_months': settings.CONTACT_RETENTION_MONTHS,
        'course_groups': course_groups(_active_courses()),
        'json_ld': seo.home_ld(),
        'video_playlists': video_playlists,
        'projects': projects,
        'total_courses': total_courses,
        'total_lessons': total_lessons,
        'total_quizzes': total_quizzes,
    })


def courses(request):
    active_courses = _active_courses()
    # tylko tagi używane przez aktywne kursy (bez pozostałości po kursach testowych)
    all_tags = Tag.objects.annotate(
        active_count=Count('course', filter=Q(course__is_active=True))
    ).filter(active_count__gt=0)
    
    return render(request, 'main_app/courses.html', {
        'courses': active_courses,
        'tags': all_tags,
        'page_title': seo.page_title('Kursy programowania i IT online za darmo'),
        'page_description': 'Lista darmowych kursów: Python, C++, C#, HTML, CSS, JavaScript, PHP, SQL, Git, Docker, Linux oraz przygotowanie do INF.02, INF.03 i matury z informatyki.',
        'json_ld': seo.catalog_ld([c for c in active_courses if c.lesson_count],
                                  crumbs(('Kursy', reverse('courses')))),
    })

def course_detail(request, slug):
    """Strona kursu: opis, spis lekcji i podobne kursy."""
    course = get_object_or_404(Course.objects.prefetch_related('tags'), slug=slug, is_active=True)
    lessons = list(
        course.lessons.select_related('quiz', 'practicaltask').defer('content_markdown').order_by('order')
    )
    sections = lesson_toc(course, lessons)
    rows = [r for s in sections for r in s['lessons']]
    quizzes = sum(r['has_quiz'] for r in rows)
    tasks = sum(r['has_task'] for r in rows)
    stats = [
        (len(rows), plural_pl(len(rows), 'lekcja', 'lekcje', 'lekcji'), 'fa-book-open'),
        (quizzes, plural_pl(quizzes, 'quiz', 'quizy', 'quizów'), 'fa-circle-question'),
        (tasks, plural_pl(tasks, 'zadanie', 'zadania', 'zadań'), 'fa-code'),
    ]
    if sections[0]['name']:
        stats.append((len(sections), plural_pl(len(sections), 'dział', 'działy', 'działów'), 'fa-layer-group'))

    tag_ids = [t.id for t in course.tags.all()]
    suggested_courses = Course.objects.filter(is_active=True, tags__in=tag_ids).exclude(id=course.id).annotate(
        shared=Count('tags', distinct=True), lesson_count=Count('lessons', distinct=True)
    ).filter(lesson_count__gt=0).order_by('-shared', 'id')[:3]
    suggested_courses = list(suggested_courses)
    for c in suggested_courses:
        c.lesson_word = plural_pl(c.lesson_count, 'lekcja', 'lekcje', 'lekcji')

    trail = course_crumbs(course)
    return render(request, 'main_app/course_detail.html', {
        'course': course,
        'lessons': lessons,
        'sections': sections,
        'stats': [s for s in stats if s[0]],
        'suggested_courses': suggested_courses,
        'crumbs': trail,
        'page_title': seo.course_title(course),
        'page_description': seo.shorten(course.short_description),
        'json_ld': seo.course_ld(course, sections, trail),
        'noindex': not lessons,
    })


def course_lessons(request, course_slug):
    """Dawny osobny spis lekcji, dziś część strony kursu."""
    course = get_object_or_404(Course, slug=course_slug, is_active=True)
    return redirect(course, permanent=True)


def plural_pl(n, one, few, many):
    if n == 1:
        return one
    if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14):
        return few
    return many

def lesson_detail(request, course_slug, lesson_slug):
    # Optimize with select_related to avoid extra query for course
    lesson = get_object_or_404(
        Lesson.objects.select_related('course'),
        course__slug=course_slug,
        slug=lesson_slug,
        course__is_active=True
    )
    siblings = list(
        Lesson.objects.filter(course=lesson.course).only('id', 'title', 'slug', 'order')
    )
    index = next((i for i, l in enumerate(siblings) if l.id == lesson.id), 0)
    prev_lesson = siblings[index - 1] if index > 0 else None
    next_lesson = siblings[index + 1] if index + 1 < len(siblings) else None

    # Markdown + kolorowanie kodu liczymy raz na wersję lekcji
    key = f'lesson:{lesson.pk}:{lesson.updated_at.timestamp()}'
    content = cache.get(key)
    if content is None:
        content = render_code_blocks(lesson.content_html)
        cache.set(key, content, 24 * 3600)
    description = seo.description_from_html(content, lesson.course.short_description)
    trail = course_crumbs(lesson.course, (lesson.title, lesson.get_absolute_url()))

    return render(request, 'main_app/lesson_detail.html', {
        'course': lesson.course,
        'content': content,
        'page_title': seo.lesson_title(lesson),
        'page_description': description,
        'json_ld': seo.lesson_ld(lesson, description, trail),
        'crumbs': trail,
        'lesson': lesson,
        'tool_links': links_for(lesson.course.slug, lesson.slug),
        'lesson_number': index + 1,
        'lessons_total': len(siblings),
        'prev_lesson': prev_lesson,
        'next_lesson': next_lesson,
    })

def quiz_detail(request, course_slug, lesson_slug):
    # Optimize with select_related and prefetch_related
    lesson = get_object_or_404(
        Lesson.objects.select_related('course'),
        course__slug=course_slug,
        slug=lesson_slug,
        course__is_active=True
    )

    # Check if quiz exists
    if not hasattr(lesson, 'quiz'):
        raise Http404("Quiz does not exist for this lesson")

    quiz = lesson.quiz
    questions = quiz.questions.prefetch_related('answers').order_by('order')

    url = reverse('quiz_detail', args=[course_slug, lesson_slug])
    trail = course_crumbs(lesson.course, (lesson.title, lesson.get_absolute_url()), ('Quiz', url))
    count = len(questions)
    description = seo.shorten(
        f'Quiz „{quiz.title}” ({count} {plural_pl(count, "pytanie", "pytania", "pytań")}) do kursu '
        f'{lesson.course.title}. {quiz.description or "Sprawdź, ile pamiętasz z lekcji."} Od razu widzisz wynik i wyjaśnienia.')

    return render(request, 'main_app/quiz_detail.html', {
        'course': lesson.course,
        'crumbs': trail,
        'question_word': plural_pl(count, 'pytanie', 'pytania', 'pytań'),
        'page_title': seo.lesson_title(lesson, 'Quiz: '),
        'page_description': description,
        'json_ld': seo.lesson_ld(lesson, description, trail, 'Quiz', url, f'Quiz: {quiz.title}'),
        'lesson': lesson,
        'quiz': quiz,
        'questions': questions,
    })

def quiz_submit(request, course_slug, lesson_slug):
    if request.method != 'POST':
        return redirect('quiz_detail', course_slug=course_slug, lesson_slug=lesson_slug)

    # Optimize with select_related
    lesson = get_object_or_404(
        Lesson.objects.select_related('course'),
        course__slug=course_slug,
        slug=lesson_slug,
        course__is_active=True
    )

    # Check if quiz exists
    if not hasattr(lesson, 'quiz'):
        raise Http404("Quiz does not exist for this lesson")

    quiz = lesson.quiz
    questions = quiz.questions.prefetch_related('answers').order_by('order')

    # Create a dictionary of all answers for O(1) lookup instead of querying in loop
    all_answer_ids = [request.POST.get(f'question_{q.id}') for q in questions if request.POST.get(f'question_{q.id}')]
    answers_dict = {
        str(answer.id): answer
        for answer in Answer.objects.filter(id__in=all_answer_ids).select_related('question')
    }

    total_questions = len(questions)
    correct_answers = 0
    results = []

    for question in questions:
        selected_answer_id = request.POST.get(f'question_{question.id}')
        selected_answer = None
        is_correct = False

        if selected_answer_id and selected_answer_id in answers_dict:
            selected_answer = answers_dict[selected_answer_id]
            is_correct = selected_answer.is_correct
            if is_correct:
                correct_answers += 1

        # Use prefetched answers instead of filter
        correct_answer = next((a for a in question.answers.all() if a.is_correct), None)

        results.append({
            'question': question,
            'selected_answer': selected_answer,
            'is_correct': is_correct,
            'correct_answer': correct_answer
        })

    score = round((correct_answers / total_questions) * 100) if total_questions > 0 else 0
    incorrect_answers = total_questions - correct_answers

    return render(request, 'main_app/quiz_result.html', {
        'course': lesson.course,
        'lesson': lesson,
        'quiz': quiz,
        'results': results,
        'total_questions': total_questions,
        'correct_answers': correct_answers,
        'incorrect_answers': incorrect_answers,
        'score': score,
        'crumbs': course_crumbs(lesson.course, (lesson.title, lesson.get_absolute_url()),
                                ('Quiz', reverse('quiz_detail', args=[course_slug, lesson_slug]))),
        'noindex': True,
    })

def practical_task_detail(request, course_slug, lesson_slug):
    # Optimize with select_related
    lesson = get_object_or_404(
        Lesson.objects.select_related('course'),
        course__slug=course_slug,
        slug=lesson_slug,
        course__is_active=True
    )

    # Check if practical task exists
    if not hasattr(lesson, 'practicaltask'):
        raise Http404("Practical task does not exist for this lesson")

    task = lesson.practicaltask

    url = reverse('practical_task_detail', args=[course_slug, lesson_slug])
    trail = course_crumbs(lesson.course, (lesson.title, lesson.get_absolute_url()), ('Zadanie', url))
    description = seo.description_from_html(
        task.content_html, f'Zadanie praktyczne do lekcji „{lesson.title}” ({lesson.course.title}).')
    name = seo.course_name(lesson.course)

    return render(request, 'main_app/practical_task_detail.html', {
        'course': lesson.course,
        'lesson': lesson,
        'task': task,
        'crumbs': trail,
        'page_title': seo.page_title(f'{task.title} – zadanie, {name}'),
        'page_description': description,
        'json_ld': seo.lesson_ld(lesson, description, trail, 'Zadanie praktyczne', url, task.title),
    })

def blog_list(request):
    posts = BlogPost.objects.filter(
        is_published=True
    ).only('id', 'title', 'slug', 'short_description', 'author_name', 'published_date').order_by('-published_date')
    return render(request, 'main_app/blog_list.html', {
        'posts': posts,
        'page_title': seo.page_title('Blog o programowaniu i IT'),
        'page_description': 'Artykuły o programowaniu, bezpieczeństwie, sztucznej inteligencji i pracy w IT, pisane prostym językiem dla uczniów i początkujących.',
    })


def blog_post_detail(request, slug):
    blog_post = get_object_or_404(BlogPost, slug=slug, is_published=True)
    trail = crumbs(('Blog', reverse('blog_list')), (blog_post.title, blog_post.get_absolute_url()))
    return render(request, 'main_app/blog_post_detail.html', {
        'crumbs': trail,
        'page_title': seo.page_title(blog_post.title),
        'page_description': seo.shorten(blog_post.short_description),
        'json_ld': seo.post_ld(blog_post, trail),
        'blog_post': blog_post,
    })


def page_not_found(request, exception):
    return render(request, '404.html', {'page_title': seo.page_title('Nie ma takiej strony'), 'noindex': True}, status=404)


def privacy_policy(request):
    return render(request, 'main_app/privacy_policy.html', {
        'contact_retention_months': settings.CONTACT_RETENTION_MONTHS,
        'page_title': seo.page_title('Polityka prywatności'),
        'page_description': 'Jakie dane przetwarza serwis szybkie-kursiki.pl, w jakim celu i jakie masz prawa.',
    })


def _unique_slug(base_slug, model_class, exclude_id=None):
    slug = base_slug
    counter = 1
    qs = model_class.objects.filter(slug=slug)
    if exclude_id:
        qs = qs.exclude(id=exclude_id)
    while qs.exists():
        slug = f"{base_slug}-{counter}"
        counter += 1
        qs = model_class.objects.filter(slug=slug)
        if exclude_id:
            qs = qs.exclude(id=exclude_id)
    return slug


@csrf_exempt
def import_course(request):
    # Log incoming request details for debugging
    logger.info(f"Import course endpoint called - Method: {request.method}, Path: {request.path}, Content-Type: {request.content_type}")

    if request.method != 'POST':
        logger.warning(f"Method not allowed: {request.method} (expected POST)")
        return JsonResponse({
            'error': 'Method not allowed',
            'received_method': request.method,
            'expected_method': 'POST'
        }, status=405)

    token = request.headers.get('X-Import-Token', '')
    expected_token = os.environ.get('COURSE_IMPORT_TOKEN', '')
    if not expected_token or token != expected_token:
        return JsonResponse({'error': 'Unauthorized'}, status=403)

    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)

    try:
        course_data = data.get('course', {})
        lessons_data = data.get('lessons', [])

        if not course_data.get('title') or not lessons_data:
            return JsonResponse({'error': 'Missing course title or lessons'}, status=400)

        # Create or get tags
        tags = []
        for tag_name in course_data.get('tags', []):
            tag_slug = slugify(tag_name)
            tag, _ = Tag.objects.get_or_create(
                slug=tag_slug,
                defaults={'name': tag_name}
            )
            tags.append(tag)

        # Create course as draft (is_active=False)
        course_slug = _unique_slug(
            slugify(course_data['title']),
            Course
        )
        course = Course.objects.create(
            title=course_data['title'],
            slug=course_slug,
            short_description=course_data.get('short_description', ''),
            description=course_data.get('description', ''),
            icon=course_data.get('icon', 'fas fa-code'),
            is_active=False,
        )
        course.tags.set(tags)

        # Create lessons with quizzes and tasks
        for lesson_data in lessons_data:
            lesson_slug = _unique_slug(
                slugify(lesson_data.get('title', 'lekcja')),
                Lesson
            )
            lesson = Lesson.objects.create(
                course=course,
                title=lesson_data['title'],
                slug=lesson_slug,
                order=lesson_data.get('order', 0),
                content_markdown=lesson_data.get('content_markdown', ''),
            )

            # Create quiz if provided
            quiz_data = lesson_data.get('quiz')
            if quiz_data and quiz_data.get('questions'):
                quiz = Quiz.objects.create(
                    lesson=lesson,
                    title=quiz_data.get('title', f'Quiz - {lesson.title}'),
                    description=quiz_data.get('description', ''),
                )
                for q_idx, q_data in enumerate(quiz_data['questions']):
                    question = Question.objects.create(
                        quiz=quiz,
                        text=q_data.get('text', ''),
                        order=q_data.get('order', q_idx),
                        explanation=q_data.get('explanation', ''),
                    )
                    for a_idx, a_data in enumerate(q_data.get('answers', [])):
                        Answer.objects.create(
                            question=question,
                            text=a_data.get('text', ''),
                            is_correct=a_data.get('is_correct', False),
                            order=a_data.get('order', a_idx),
                        )

            # Create practical task if provided
            task_data = lesson_data.get('practical_task')
            if task_data and task_data.get('title'):
                task_slug = _unique_slug(
                    slugify(task_data.get('title', 'zadanie')),
                    PracticalTask
                )
                PracticalTask.objects.create(
                    lesson=lesson,
                    title=task_data['title'],
                    slug=task_slug,
                    content_markdown=task_data.get('content_markdown', ''),
                    instructions_markdown=task_data.get('instructions_markdown', ''),
                    example_markdown=task_data.get('example_markdown', ''),
                    hints_markdown=task_data.get('hints_markdown', ''),
                    solution_markdown=task_data.get('solution_markdown', ''),
                )

        logger.info(f"Imported draft course: {course.title} (slug: {course.slug})")

        return JsonResponse({
            'status': 'ok',
            'course_id': course.id,
            'course_slug': course.slug,
            'course_title': course.title,
            'lessons_count': len(lessons_data),
            'admin_url': f'/admin/main_app/course/{course.id}/change/',
        })

    except Exception as e:
        logger.error(f"Course import error: {e}", exc_info=True)
        return JsonResponse({'error': str(e)}, status=500)
