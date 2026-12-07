from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('main_app', '0005_seed_learning_paths'),
    ]

    operations = [
        migrations.DeleteModel(name='PathStep'),
        migrations.DeleteModel(name='LearningPath'),
    ]
