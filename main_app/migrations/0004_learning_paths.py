import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('main_app', '0003_practicaltask_solution_visible'),
    ]

    operations = [
        migrations.CreateModel(
            name='LearningPath',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('title', models.CharField(max_length=150, verbose_name='Tytuł ścieżki')),
                ('slug', models.SlugField(max_length=150, unique=True, verbose_name='Slug')),
                ('short_description', models.CharField(max_length=250, verbose_name='Krótki opis')),
                ('description', models.TextField(blank=True, help_text='Dla kogo jest ta ścieżka i co umiesz po jej ukończeniu', verbose_name='Opis')),
                ('icon', models.CharField(default='fas fa-route', help_text='Klasa ikony Font Awesome (np. fas fa-route)', max_length=50, verbose_name='Ikona')),
                ('level', models.CharField(choices=[('beginner', 'Od zera'), ('intermediate', 'Średniozaawansowany'), ('exam', 'Egzamin zawodowy')], default='beginner', max_length=20, verbose_name='Poziom')),
                ('order', models.PositiveIntegerField(default=0, verbose_name='Kolejność')),
                ('is_active', models.BooleanField(default=True, verbose_name='Aktywna')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Data utworzenia')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='Data aktualizacji')),
            ],
            options={
                'verbose_name': 'Ścieżka nauki',
                'verbose_name_plural': 'Ścieżki nauki',
                'ordering': ['order', 'title'],
            },
        ),
        migrations.CreateModel(
            name='PathStep',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('order', models.PositiveIntegerField(default=0, verbose_name='Kolejność')),
                ('external_title', models.CharField(blank=True, max_length=150, verbose_name='Tytuł (narzędzie/wideo)')),
                ('external_url', models.URLField(blank=True, verbose_name='Link (narzędzie/wideo)')),
                ('external_icon', models.CharField(blank=True, default='fas fa-toolbox', max_length=50, verbose_name='Ikona (narzędzie/wideo)')),
                ('note', models.CharField(blank=True, help_text='Krótko: czego się tu nauczysz / co przećwiczysz', max_length=300, verbose_name='Co robisz w tym kroku')),
                ('course', models.ForeignKey(blank=True, help_text='Wybierz kurs z platformy ALBO podaj zewnętrzny link poniżej', null=True, on_delete=django.db.models.deletion.CASCADE, related_name='path_steps', to='main_app.course', verbose_name='Kurs')),
                ('path', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='steps', to='main_app.learningpath', verbose_name='Ścieżka')),
            ],
            options={
                'verbose_name': 'Krok ścieżki',
                'verbose_name_plural': 'Kroki ścieżki',
                'ordering': ['order', 'id'],
            },
        ),
    ]
