from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('main_app', '0002_project'),
    ]

    operations = [
        migrations.AddField(
            model_name='practicaltask',
            name='solution_visible',
            field=models.BooleanField(
                default=False,
                help_text='Domyślnie rozwiązanie jest zablokowane. Zaznacz, aby uczniowie mogli je zobaczyć.',
                verbose_name='Rozwiązanie widoczne dla uczniów',
            ),
        ),
    ]
