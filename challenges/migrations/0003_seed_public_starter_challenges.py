from django.db import migrations


STARTER_CHALLENGES = [
    {
        'title': 'Morning 5K streak',
        'description': 'Three early runs before Sunday.',
        'target_count': 3,
    },
    {
        'title': 'Cook a new recipe',
        'description': 'Pick one dish you have never made before.',
        'target_count': 1,
    },
    {
        'title': 'Read 30 pages',
        'description': 'A quiet evening challenge.',
        'target_count': 30,
    },
]


def create_public_starter_challenges(apps, schema_editor):
    User = apps.get_model('challenges', 'User')
    Challenge = apps.get_model('challenges', 'Challenge')

    starter_user, _created = User.objects.get_or_create(
        username='starter',
        defaults={
            'display_name': 'Challenges',
            'email': 'starter@example.com',
            'is_active': False,
        },
    )

    for challenge_data in STARTER_CHALLENGES:
        Challenge.objects.get_or_create(
            creator=starter_user,
            title=challenge_data['title'],
            defaults={
                'description': challenge_data['description'],
                'target_count': challenge_data['target_count'],
                'visibility': 'public',
            },
        )


def remove_public_starter_challenges(apps, schema_editor):
    User = apps.get_model('challenges', 'User')
    Challenge = apps.get_model('challenges', 'Challenge')

    starter_user = User.objects.filter(username='starter').first()
    if not starter_user:
        return

    Challenge.objects.filter(
        creator=starter_user,
        title__in=[challenge['title'] for challenge in STARTER_CHALLENGES],
    ).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('challenges', '0002_challengeparticipation_progress'),
    ]

    operations = [
        migrations.RunPython(
            create_public_starter_challenges,
            remove_public_starter_challenges,
        ),
    ]
