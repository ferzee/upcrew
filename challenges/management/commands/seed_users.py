import random
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from challenges.badges import award_badges
from challenges.models import Challenge, ChallengeParticipation, Follow, User

USERS = [
    ('alice_chen',    'Alice Chen',     'Running every day until it becomes effortless.'),
    ('ben_okafor',    'Ben Okafor',     'Finishing my first novel, one page at a time.'),
    ('carla_voss',    'Carla Voss',     'Chasing 12 new recipes this year.'),
    ('david_park',    'David Park',     'Learning Japanese from absolute zero.'),
    ('elena_ruiz',    'Elena Ruiz',     'Reading 50 books before the year is out.'),
    ('felix_huang',   'Felix Huang',    'Building the cold-shower habit, slowly.'),
    ('grace_ito',     'Grace Ito',      'Cycling coast to coast this summer.'),
    ('hana_muller',   'Hana Müller',    'Writing 500 words every morning before coffee.'),
    ('ibrahim_ali',   'Ibrahim Ali',    '100 push-ups a day, 90 days straight.'),
    ('julia_santos',  'Julia Santos',   'Learning to surf before I turn 30.'),
    ('kai_nakamura',  'Kai Nakamura',   'Working through my marathon bucket list.'),
    ('lena_kowalski', 'Lena Kowalski',  'Sketching one thing every single day.'),
    ('marco_ricci',   'Marco Ricci',    'Saving up for a long trip through Japan.'),
    ('nina_petrov',   'Nina Petrov',    'Screen-free after 9 pm, no exceptions.'),
    ('omar_hassan',   'Omar Hassan',    'Teaching myself guitar from scratch.'),
    ('priya_sharma',  'Priya Sharma',   'Ten minutes of meditation every morning.'),
    ('quinn_davis',   'Quinn Davis',    '10,000 steps a day, rain or shine.'),
    ('rosa_lima',     'Rosa Lima',      'Digital detox every weekend.'),
    ('sam_wilson',    'Sam Wilson',     'Learning to actually cook proper meals.'),
    ('tara_nguyen',   'Tara Nguyen',    'Swimming 1 km every single week.'),
]

CHALLENGES = [
    # (creator, title, description, visibility, target_value, target_unit, days_ago, progress, status)
    ('alice_chen',    'Run every morning',          'Lace up and go, no matter the weather.',            'public',  30,  'runs',    18, 73,  'in_progress'),
    ('alice_chen',    '5K under 25 minutes',        'Slow build, then push.',                            'private',  1,  'race',     5, 40,  'in_progress'),
    ('ben_okafor',    'Write 1000 words a day',     'A novel does not write itself.',                    'public',  50, 'chapters', 22, 60,  'in_progress'),
    ('ben_okafor',    'Finish the first draft',     'No editing until the end.',                         'shared',   1,  'draft',   30,  0,   'in_progress'),
    ('carla_voss',    'Cook 12 new recipes',        'One new dish per month, minimum.',                  'public',  12, 'recipes',  14, 50,  'in_progress'),
    ('carla_voss',    'No takeaway for a month',    'Cook at home, every meal.',                         'private',  1,  'month',    8, 80,  'in_progress'),
    ('david_park',    'Learn 1000 kanji',           'One kanji a day keeps the forgetting away.',        'public', 1000, 'kanji',   45, 35,  'in_progress'),
    ('david_park',    'Finish Genki I',             'The textbook that has been on my shelf for years.', 'shared',   1,  'book',    10, 20,  'in_progress'),
    ('elena_ruiz',    'Read 50 books',              'Fiction, non-fiction, poetry — all counts.',        'public',  50, 'books',    60, 42,  'in_progress'),
    ('elena_ruiz',    'One poem a week',            'Read or write — either works.',                     'shared',  52, 'poems',    20, 15,  'in_progress'),
    ('felix_huang',   'Cold shower every morning',  'Start warm, end cold.',                             'public',  90, 'days',     12, 55,  'in_progress'),
    ('grace_ito',     'Cycle 500 km',               'Long rides on weekends, commutes on weekdays.',     'public', 500, 'km',       35, 68,  'in_progress'),
    ('grace_ito',     'Climb every local hill',     'Map them, tick them off.',                          'private', 20, 'hills',    14, 25,  'in_progress'),
    ('hana_muller',   'Morning pages every day',    '500 words before the world wakes up.',              'public',  90, 'mornings', 28, 90,  'in_progress'),
    ('hana_muller',   'Finish a short story',       'Draft, revise, done.',                              'shared',   1, 'story',    40, 100, 'completed'),
    ('ibrahim_ali',   '100 push-ups a day',         '90 days. No rest days.',                            'public',  90, 'days',     50, 55,  'in_progress'),
    ('ibrahim_ali',   'Pull-up progression',        'From zero to ten.',                                 'private', 10, 'reps',      7, 30,  'in_progress'),
    ('julia_santos',  'Learn to surf',              'Lessons first, then open water.',                   'public',  20, 'sessions', 25, 40,  'in_progress'),
    ('kai_nakamura',  'Run a sub-3h marathon',      'The one goal I keep almost reaching.',              'public',   1, 'race',     90, 100, 'completed'),
    ('kai_nakamura',  'Run Berlin Marathon',        'Registered. Now I have to train.',                  'shared',   1, 'race',     30, 55,  'in_progress'),
    ('lena_kowalski', 'Daily sketch challenge',     'One drawing per day, 365 days.',                    'public', 365, 'sketches', 80, 65,  'in_progress'),
    ('lena_kowalski', 'Watercolour a landscape',    'Finish a proper painting for once.',                'private',  1, 'painting', 15, 10,  'in_progress'),
    ('marco_ricci',   'Save €5000 for Japan',       'Skip the coffee. Pack the savings.',                'shared', 5000, '€',       60, 70,  'in_progress'),
    ('nina_petrov',   'No screens after 9 pm',      'Phone down. Book up.',                              'public',  30, 'days',     10, 100, 'completed'),
    ('nina_petrov',   'Read before bed every night','Replace doom-scrolling with pages.',                'public',  60, 'nights',   20, 40,  'in_progress'),
    ('omar_hassan',   'Learn 10 guitar chords',     'Start with G, C, D. Build from there.',             'public',  10, 'chords',   15, 50,  'in_progress'),
    ('priya_sharma',  'Meditate 10 min daily',      'Morning only. Keep it simple.',                     'public',  60, 'sessions', 40, 75,  'in_progress'),
    ('quinn_davis',   '10k steps every day',        'Walk more, sit less.',                              'public',  30, 'days',     22, 80,  'in_progress'),
    ('rosa_lima',     'Weekend digital detox',      'No phone from Friday night to Sunday noon.',        'public',  12, 'weekends', 8,  50,  'in_progress'),
    ('sam_wilson',    'Cook a proper meal weekly',  'No ready meals. Real ingredients only.',            'public',  52, 'meals',    16, 30,  'in_progress'),
    ('tara_nguyen',   'Swim 1 km a week',           'Pool or open water — both count.',                  'public',  52, 'km',       30, 60,  'in_progress'),
    ('tara_nguyen',   'Triathlon finish',           'The swim leg is the scary part.',                   'shared',   1, 'race',     45, 100, 'completed'),
]

# (follower, following) pairs
FOLLOWS = [
    ('alice_chen', 'grace_ito'),
    ('alice_chen', 'kai_nakamura'),
    ('alice_chen', 'quinn_davis'),
    ('alice_chen', 'tara_nguyen'),
    ('ben_okafor', 'hana_muller'),
    ('ben_okafor', 'elena_ruiz'),
    ('ben_okafor', 'lena_kowalski'),
    ('carla_voss', 'sam_wilson'),
    ('carla_voss', 'priya_sharma'),
    ('carla_voss', 'julia_santos'),
    ('david_park', 'kai_nakamura'),
    ('david_park', 'nina_petrov'),
    ('elena_ruiz', 'ben_okafor'),
    ('elena_ruiz', 'hana_muller'),
    ('elena_ruiz', 'lena_kowalski'),
    ('felix_huang', 'ibrahim_ali'),
    ('felix_huang', 'quinn_davis'),
    ('grace_ito',  'alice_chen'),
    ('grace_ito',  'kai_nakamura'),
    ('grace_ito',  'tara_nguyen'),
    ('hana_muller', 'ben_okafor'),
    ('hana_muller', 'elena_ruiz'),
    ('ibrahim_ali', 'felix_huang'),
    ('ibrahim_ali', 'quinn_davis'),
    ('julia_santos', 'tara_nguyen'),
    ('julia_santos', 'grace_ito'),
    ('kai_nakamura', 'alice_chen'),
    ('kai_nakamura', 'grace_ito'),
    ('kai_nakamura', 'tara_nguyen'),
    ('lena_kowalski', 'hana_muller'),
    ('lena_kowalski', 'ben_okafor'),
    ('marco_ricci', 'david_park'),
    ('nina_petrov', 'priya_sharma'),
    ('nina_petrov', 'rosa_lima'),
    ('omar_hassan', 'sam_wilson'),
    ('priya_sharma', 'nina_petrov'),
    ('priya_sharma', 'rosa_lima'),
    ('quinn_davis', 'alice_chen'),
    ('quinn_davis', 'tara_nguyen'),
    ('rosa_lima',  'nina_petrov'),
    ('sam_wilson', 'carla_voss'),
    ('tara_nguyen', 'grace_ito'),
    ('tara_nguyen', 'kai_nakamura'),
    ('tara_nguyen', 'alice_chen'),
    # demo user follows a handful
    ('demo', 'alice_chen'),
    ('demo', 'grace_ito'),
    ('demo', 'kai_nakamura'),
    ('demo', 'hana_muller'),
    ('demo', 'elena_ruiz'),
]

# (participant_username, challenge_title) — join someone else's public challenge
PARTICIPATIONS = [
    ('grace_ito',     'Run every morning'),
    ('quinn_davis',   'Run every morning'),
    ('tara_nguyen',   'Run every morning'),
    ('alice_chen',    'Cycle 500 km'),
    ('kai_nakamura',  'Cycle 500 km'),
    ('alice_chen',    '10k steps every day'),
    ('grace_ito',     '10k steps every day'),
    ('tara_nguyen',   '10k steps every day'),
    ('hana_muller',   'Write 1000 words a day'),
    ('elena_ruiz',    'Write 1000 words a day'),
    ('priya_sharma',  'Meditate 10 min daily'),
    ('nina_petrov',   'Meditate 10 min daily'),
    ('rosa_lima',     'Meditate 10 min daily'),
    ('ben_okafor',    'Read 50 books'),
    ('lena_kowalski', 'Read 50 books'),
    ('ibrahim_ali',   '100 push-ups a day'),
    ('felix_huang',   '100 push-ups a day'),
    ('julia_santos',  'Swim 1 km a week'),
    ('grace_ito',     'Swim 1 km a week'),
    ('alice_chen',    'Daily sketch challenge'),
    ('sam_wilson',    'Cook 12 new recipes'),
    ('carla_voss',    'Cook a proper meal weekly'),
    ('omar_hassan',   'Weekend digital detox'),
    ('nina_petrov',   'Weekend digital detox'),
    ('kai_nakamura',  'Run Berlin Marathon'),
    ('alice_chen',    'Run a sub-3h marathon'),
]


class Command(BaseCommand):
    help = 'Seed the database with mock users, challenges, follows, and participations'

    def add_arguments(self, parser):
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Remove existing seed users before re-seeding',
        )

    def handle(self, *args, **options):
        rng = random.Random(42)

        if options['clear']:
            seed_usernames = {u[0] for u in USERS}
            deleted, _ = User.objects.filter(username__in=seed_usernames).delete()
            self.stdout.write(f'Cleared {deleted} existing seed records.')

        # ── Users ────────────────────────────────────────────────
        user_map = {}
        for username, display_name, bio in USERS:
            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    'display_name': display_name,
                    'bio': bio,
                    'email': f'{username}@example.com',
                },
            )
            user.set_unusable_password()
            user.save(update_fields=['password'])
            user_map[username] = user
            verb = 'Created' if created else 'Found'
            self.stdout.write(f'  {verb} user: {display_name}')

        # Include demo user in map for follow seeds
        try:
            user_map['demo'] = User.objects.get(username='demo')
        except User.DoesNotExist:
            pass

        self.stdout.write(self.style.SUCCESS(f'Users: {len(user_map)} ready'))

        # ── Challenges ───────────────────────────────────────────
        challenge_map = {}
        now = timezone.now()
        for (creator_name, title, description, visibility,
             target_value, target_unit, days_ago, progress, status) in CHALLENGES:
            creator = user_map.get(creator_name)
            if not creator:
                continue

            created_at = now - timedelta(days=days_ago, hours=rng.randint(0, 23))
            challenge, created = Challenge.objects.get_or_create(
                creator=creator,
                title=title,
                defaults={
                    'description': description,
                    'visibility': visibility,
                    'target_value': target_value,
                    'target_unit': target_unit,
                    'created_at': created_at,
                },
            )
            challenge_map[title] = challenge

            # Creator participation
            completed_at = None
            part_status = ChallengeParticipation.Status.IN_PROGRESS
            part_progress = progress
            if status == 'completed':
                part_status = ChallengeParticipation.Status.COMPLETED
                part_progress = 100
                completed_at = now - timedelta(days=rng.randint(1, days_ago))

            participation, _ = ChallengeParticipation.objects.get_or_create(
                challenge=challenge,
                user=creator,
                defaults={
                    'status': part_status,
                    'progress': part_progress,
                    'completed_at': completed_at,
                    'updated_at': now - timedelta(days=rng.randint(0, max(1, days_ago // 3))),
                },
            )

        self.stdout.write(self.style.SUCCESS(f'Challenges: {len(challenge_map)} ready'))

        # ── Extra participations (joining other people's challenges) ──
        accents = ['coral', 'green', 'blue']
        for participant_name, challenge_title in PARTICIPATIONS:
            participant = user_map.get(participant_name)
            challenge = challenge_map.get(challenge_title)
            if not participant or not challenge:
                continue
            if challenge.creator_id == participant.id:
                continue

            progress = rng.randint(10, 90)
            updated_at = now - timedelta(days=rng.randint(0, 14), hours=rng.randint(0, 23))
            ChallengeParticipation.objects.get_or_create(
                challenge=challenge,
                user=participant,
                defaults={
                    'status': ChallengeParticipation.Status.IN_PROGRESS,
                    'progress': progress,
                    'updated_at': updated_at,
                },
            )

        self.stdout.write(self.style.SUCCESS('Participations seeded'))

        # ── Follows ──────────────────────────────────────────────
        follow_count = 0
        for follower_name, following_name in FOLLOWS:
            follower = user_map.get(follower_name)
            following = user_map.get(following_name)
            if not follower or not following or follower.id == following.id:
                continue
            _, created = Follow.objects.get_or_create(
                follower=follower,
                following=following,
            )
            if created:
                follow_count += 1

        self.stdout.write(self.style.SUCCESS(f'Follows: {follow_count} created'))

        # ── Badges ───────────────────────────────────────────────
        for user in user_map.values():
            award_badges(user)
        self.stdout.write(self.style.SUCCESS('Badges awarded'))

        self.stdout.write(self.style.SUCCESS('Seed complete.'))
