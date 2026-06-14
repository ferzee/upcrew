from .models import Challenge, ChallengeParticipation, UserBadge

BADGE_REGISTRY = [
    {
        'slug': 'first_finish',
        'label': 'First Finish',
        'description': 'Complete your first challenge',
        'tone': 'coral',
        'check': lambda user: ChallengeParticipation.objects.filter(
            user=user,
            status=ChallengeParticipation.Status.COMPLETED,
        ).exists(),
    },
    {
        'slug': 'hat_trick',
        'label': 'Hat Trick',
        'description': 'Complete 3 challenges',
        'tone': 'green',
        'check': lambda user: ChallengeParticipation.objects.filter(
            user=user,
            status=ChallengeParticipation.Status.COMPLETED,
        ).count() >= 3,
    },
    {
        'slug': 'ten_done',
        'label': 'Finisher',
        'description': 'Complete 10 challenges',
        'tone': 'blue',
        'check': lambda user: ChallengeParticipation.objects.filter(
            user=user,
            status=ChallengeParticipation.Status.COMPLETED,
        ).count() >= 10,
    },
    {
        'slug': 'social',
        'label': 'Social',
        'description': "Join 5 challenges you didn't create",
        'tone': 'green',
        'check': lambda user: ChallengeParticipation.objects.filter(
            user=user,
        ).exclude(challenge__creator=user).count() >= 5,
    },
    {
        'slug': 'creator',
        'label': 'Creator',
        'description': 'Create 3 challenges',
        'tone': 'coral',
        'check': lambda user: Challenge.objects.filter(creator=user).count() >= 3,
    },
    {
        'slug': 'go_public',
        'label': 'Open Book',
        'description': 'Make a challenge public',
        'tone': 'blue',
        'check': lambda user: Challenge.objects.filter(
            creator=user,
            visibility=Challenge.Visibility.PUBLIC,
        ).exists(),
    },
]

BADGE_MAP = {b['slug']: b for b in BADGE_REGISTRY}


def award_badges(user):
    already_earned = set(
        UserBadge.objects.filter(user=user).values_list('slug', flat=True)
    )
    for badge in BADGE_REGISTRY:
        if badge['slug'] not in already_earned and badge['check'](user):
            UserBadge.objects.get_or_create(user=user, slug=badge['slug'])
