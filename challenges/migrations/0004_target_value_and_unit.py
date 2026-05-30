from django.db import migrations, models


STARTER_UNITS = {
    'Morning 5K streak': 'runs',
    'Cook a new recipe': 'recipe',
    'Read 30 pages': 'pages',
}


def set_target_units(apps, schema_editor):
    Challenge = apps.get_model('challenges', 'Challenge')

    for title, unit in STARTER_UNITS.items():
        Challenge.objects.filter(title=title).update(target_unit=unit)


class Migration(migrations.Migration):

    dependencies = [
        ('challenges', '0003_seed_public_starter_challenges'),
    ]

    operations = [
        migrations.RenameField(
            model_name='challenge',
            old_name='target_count',
            new_name='target_value',
        ),
        migrations.AddField(
            model_name='challenge',
            name='target_unit',
            field=models.CharField(blank=True, default='times', max_length=40),
        ),
        migrations.RunPython(set_target_units, migrations.RunPython.noop),
    ]
