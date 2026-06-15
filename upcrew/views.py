from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .badges import BADGE_MAP, BADGE_REGISTRY, award_badges
from .forms import ChallengeForm, ChallengeProgressForm, ProfileForm, SignUpForm
from .models import Challenge, ChallengeParticipation, Follow, User, UserBadge


def dashboard(request):
    if not request.user.is_authenticated:
        public_count = Challenge.objects.filter(
            visibility=Challenge.Visibility.PUBLIC,
        ).count()
        return render(request, 'upcrew/landing.html', {'public_count': public_count})

    user = request.user
    challenge_cards = _challenge_cards(user)
    counts = _challenge_counts(user)

    context = {
        'active_nav': 'today',
        'challenge_cards': challenge_cards,
        'active_count': counts['active'],
        'completed_count': counts['completed'],
        'shared_count': counts['shared'],
        'today': timezone.localdate(),
    }
    return render(request, 'upcrew/dashboard.html', context)


def signup(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    form = SignUpForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        return redirect('dashboard')

    return render(request, 'upcrew/signup.html', {'form': form})


@login_required
def challenge_create(request):
    form = ChallengeForm(request.POST or None)

    if request.method == 'POST' and form.is_valid():
        challenge = form.save(commit=False)
        challenge.creator = request.user
        challenge.save()
        ChallengeParticipation.objects.get_or_create(
            challenge=challenge,
            user=challenge.creator,
            defaults={
                'status': ChallengeParticipation.Status.IN_PROGRESS,
            },
        )
        award_badges(challenge.creator)
        return redirect('dashboard')

    return render(
        request,
        'upcrew/challenge_form.html',
        {
            'active_nav': 'create',
            'form': form,
        },
    )


@login_required
def challenge_join(request, public_id):
    challenge = get_object_or_404(
        Challenge,
        public_id=public_id,
        visibility=Challenge.Visibility.PUBLIC,
    )
    user = request.user

    if challenge.creator_id == user.id:
        return redirect('challenge-update', public_id=challenge.public_id)

    participation, _created = ChallengeParticipation.objects.get_or_create(
        challenge=challenge,
        user=user,
        defaults={
            'invited_by': challenge.creator,
            'status': ChallengeParticipation.Status.IN_PROGRESS,
        },
    )

    if participation.status == ChallengeParticipation.Status.DECLINED:
        participation.status = ChallengeParticipation.Status.IN_PROGRESS
        participation.save(update_fields=['status', 'updated_at'])

    award_badges(user)
    return redirect('challenge-update', public_id=challenge.public_id)


@login_required
def challenge_update(request, public_id):
    user = request.user
    challenge = get_object_or_404(Challenge, public_id=public_id)
    can_edit_challenge = challenge.creator_id == user.id
    participation = ChallengeParticipation.objects.filter(
        challenge=challenge,
        user=user,
    ).first()

    if not can_edit_challenge and not participation:
        raise PermissionDenied

    if not participation:
        participation = ChallengeParticipation.objects.create(
            challenge=challenge,
            user=user,
            status=ChallengeParticipation.Status.IN_PROGRESS,
        )

    challenge_form = ChallengeForm(instance=challenge)
    progress_form = ChallengeProgressForm(instance=participation)

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'save_challenge':
            if not can_edit_challenge:
                raise PermissionDenied

            challenge_form = ChallengeForm(request.POST, instance=challenge)
            if challenge_form.is_valid():
                challenge_form.save()
                award_badges(user)
                return redirect('dashboard')

        if action == 'save_progress':
            progress_form = ChallengeProgressForm(request.POST, instance=participation)
            if progress_form.is_valid():
                progress_form.save()
                return redirect('dashboard')

        if action == 'mark_done':
            progress_form = ChallengeProgressForm(request.POST, instance=participation)
            if progress_form.is_valid():
                participation = progress_form.save(commit=False)
                participation.mark_completed()
                award_badges(user)
                return redirect('challenge-list-completed')

        if action == 'reopen':
            participation.status = ChallengeParticipation.Status.IN_PROGRESS
            participation.completed_at = None
            participation.save(update_fields=['status', 'completed_at', 'updated_at'])
            return redirect('challenge-update', public_id=challenge.public_id)

        if action == 'leave':
            if can_edit_challenge:
                raise PermissionDenied
            participation.delete()
            return redirect('dashboard')

        if action == 'delete':
            if not can_edit_challenge:
                raise PermissionDenied

            challenge.delete()
            return redirect('dashboard')

    return render(
        request,
        'upcrew/challenge_update.html',
        {
            'active_nav': 'today',
            'can_edit_challenge': can_edit_challenge,
            'challenge': challenge,
            'challenge_form': challenge_form,
            'progress_form': progress_form,
            'participation': participation,
        },
    )


@login_required
def challenge_collection(request, collection):
    user = request.user
    collection_config = {
        'active': {
            'title': 'Active challenges',
            'eyebrow': 'In motion',
            'description': 'Everything you have started and still need to finish.',
            'empty_title': 'No active challenges.',
            'empty_body': 'Start something new or join a public challenge when you are ready.',
        },
        'completed': {
            'title': 'Completed challenges',
            'eyebrow': 'Finished',
            'description': 'A record of the challenges you have already completed.',
            'empty_title': 'No completed challenges yet.',
            'empty_body': 'Finished challenges will collect here as your progress reaches done.',
        },
        'shared': {
            'title': 'Shared challenges',
            'eyebrow': 'Together',
            'description': 'Challenges you created or joined that are visible beyond private mode.',
            'empty_title': 'No shared challenges yet.',
            'empty_body': 'Switch a challenge to shared or public when you want others involved.',
        },
    }

    if collection not in collection_config:
        return redirect('challenge-list-active')

    cards = _collection_cards(user, collection)
    counts = _challenge_counts(user)
    context = {
        'active_nav': 'today',
        'cards': cards,
        'collection': collection,
        'counts': counts,
        **collection_config[collection],
    }
    return render(request, 'upcrew/challenge_collection.html', context)


def explore(request):
    active_filter = request.GET.get('filter', 'all')
    if active_filter not in {'all', 'fresh', 'shared'}:
        active_filter = 'all'
    query = request.GET.get('q', '').strip()

    public_challenges = Challenge.objects.filter(
        visibility=Challenge.Visibility.PUBLIC,
    ).select_related('creator').prefetch_related('participations').annotate(
        participant_total=Count('participations', distinct=True),
    )

    if request.user.is_authenticated:
        public_challenges = public_challenges.exclude(creator=request.user)

    if query:
        public_challenges = public_challenges.filter(
            Q(title__icontains=query) | Q(description__icontains=query),
        )

    if active_filter == 'fresh':
        public_challenges = public_challenges.filter(participant_total=0)
    elif active_filter == 'shared':
        public_challenges = public_challenges.filter(participant_total__gt=0)

    public_challenges = public_challenges.order_by('-created_at')
    challenge_cards = [
        _explore_card(challenge, index)
        for index, challenge in enumerate(public_challenges[:12])
    ]

    context = {
        'active_nav': 'explore',
        'active_filter': active_filter,
        'query': query,
        'challenge_cards': challenge_cards,
        'public_count': public_challenges.count(),
        'featured_count': len(challenge_cards),
    }
    return render(request, 'upcrew/explore.html', context)


def explore_results(request):
    active_filter = request.GET.get('filter', 'all')
    if active_filter not in {'all', 'fresh', 'shared'}:
        active_filter = 'all'
    query = request.GET.get('q', '').strip()

    public_challenges = Challenge.objects.filter(
        visibility=Challenge.Visibility.PUBLIC,
    ).select_related('creator').prefetch_related('participations').annotate(
        participant_total=Count('participations', distinct=True),
    )

    if request.user.is_authenticated:
        public_challenges = public_challenges.exclude(creator=request.user)

    if query:
        public_challenges = public_challenges.filter(
            Q(title__icontains=query) | Q(description__icontains=query),
        )

    if active_filter == 'fresh':
        public_challenges = public_challenges.filter(participant_total=0)
    elif active_filter == 'shared':
        public_challenges = public_challenges.filter(participant_total__gt=0)

    public_challenges = public_challenges.order_by('-created_at')
    challenge_cards = [
        _explore_card(challenge, index)
        for index, challenge in enumerate(public_challenges[:12])
    ]

    return render(request, 'upcrew/_explore_results.html', {
        'challenge_cards': challenge_cards,
        'query': query,
        'active_filter': active_filter,
    })


@login_required
def profile(request):
    user = request.user
    participations = ChallengeParticipation.objects.filter(user=user).select_related(
        'challenge',
    )
    active_count = participations.exclude(
        status__in=[
            ChallengeParticipation.Status.COMPLETED,
            ChallengeParticipation.Status.DECLINED,
        ],
    ).count()
    completed_count = participations.filter(
        status=ChallengeParticipation.Status.COMPLETED,
    ).count()
    created_count = Challenge.objects.filter(creator=user).count()
    shared_count = Challenge.objects.filter(creator=user).exclude(
        visibility=Challenge.Visibility.PRIVATE,
    ).count()

    follower_count = Follow.objects.filter(following=user).count()
    following_count = Follow.objects.filter(follower=user).count()

    shared_circle = _following_circle(user)

    context = {
        'active_nav': 'profile',
        'profile_user': user,
        'profile_initials': _initials(user.name),
        'active_count': active_count,
        'completed_count': completed_count,
        'created_count': created_count,
        'shared_count': shared_count,
        'follower_count': follower_count,
        'following_count': following_count,
        'profile_bio': user.bio or 'Building a year of small, memorable finish lines.',
        'recent_wins': _recent_wins(user),
        'shared_circle': shared_circle,
        'following_has_more': following_count > 3,
        'badges': _user_badges(user),
    }
    return render(request, 'upcrew/profile.html', context)


@login_required
def profile_edit(request):
    form = ProfileForm(request.POST or None, instance=request.user)
    if request.method == 'POST' and form.is_valid():
        form.save()
        return redirect('profile')
    return render(request, 'upcrew/profile_edit.html', {
        'active_nav': 'profile',
        'form': form,
    })


@login_required
def settings_page(request):
    if request.method == 'POST':
        dark_mode = request.POST.get('dark_mode') == 'on'
        request.user.dark_mode = dark_mode
        request.user.save(update_fields=['dark_mode'])
        return redirect('settings')
    return render(request, 'upcrew/settings.html', {
        'active_nav': 'profile',
    })


@login_required
def account_delete(request):
    if request.method == 'POST':
        user = request.user
        logout(request)
        user.delete()
        return redirect('dashboard')
    return redirect('settings')


@login_required
def feed(request):
    user = request.user
    following_ids = list(
        Follow.objects.filter(follower=user).values_list('following_id', flat=True)
    )

    recent_participations = (
        ChallengeParticipation.objects
        .filter(
            user_id__in=following_ids,
            challenge__visibility__in=[Challenge.Visibility.PUBLIC, Challenge.Visibility.SHARED],
        )
        .exclude(status=ChallengeParticipation.Status.DECLINED)
        .select_related('user', 'challenge')
        .order_by('-updated_at')[:20]
    )

    recent_challenges = (
        Challenge.objects
        .filter(creator_id__in=following_ids, visibility=Challenge.Visibility.PUBLIC)
        .select_related('creator')
        .order_by('-created_at')[:10]
    )

    accents = ['coral', 'green', 'blue']
    items = []
    for p in recent_participations:
        if p.status == ChallengeParticipation.Status.COMPLETED:
            action = 'completed'
        elif p.progress > 0:
            action = 'updated progress on'
        else:
            action = 'joined'
        items.append({
            'type': 'participation',
            'user': p.user,
            'user_initials': _initials(p.user.name),
            'action': action,
            'challenge': p.challenge,
            'progress': p.progress if p.status == ChallengeParticipation.Status.IN_PROGRESS else None,
            'timestamp': p.updated_at,
        })

    for c in recent_challenges:
        items.append({
            'type': 'challenge',
            'user': c.creator,
            'user_initials': _initials(c.creator.name),
            'action': 'created',
            'challenge': c,
            'progress': None,
            'timestamp': c.created_at,
        })

    items.sort(key=lambda x: x['timestamp'], reverse=True)
    items = [
        {**item, 'accent': accents[i % len(accents)]}
        for i, item in enumerate(items[:20])
    ]

    context = {
        'active_nav': 'friends',
        'items': items,
        'following_count': len(following_ids),
        'is_empty': not items,
    }
    return render(request, 'upcrew/feed.html', context)


@login_required
def people_search(request):
    user = request.user
    query = request.GET.get('q', '').strip()
    result_list = _people_results(user, query)
    context = {
        'active_nav': 'friends',
        'query': query,
        'results': result_list,
    }
    return render(request, 'upcrew/people_search.html', context)


@login_required
def people_search_results(request):
    user = request.user
    query = request.GET.get('q', '').strip()
    result_list = _people_results(user, query) if len(query) >= 2 else []
    context = {
        'query': query,
        'results': result_list,
    }
    return render(request, 'upcrew/_people_results.html', context)


@login_required
def user_profile(request, username):
    current_user = request.user
    profile_user = get_object_or_404(User, username=username)

    if profile_user.id == current_user.id:
        return redirect('profile')

    is_following = Follow.objects.filter(follower=current_user, following=profile_user).exists()
    follower_count = Follow.objects.filter(following=profile_user).count()
    following_count = Follow.objects.filter(follower=profile_user).count()
    completed_count = ChallengeParticipation.objects.filter(
        user=profile_user,
        status=ChallengeParticipation.Status.COMPLETED,
    ).count()
    created_count = Challenge.objects.filter(creator=profile_user).count()

    public_challenges = list(
        Challenge.objects
        .filter(creator=profile_user, visibility=Challenge.Visibility.PUBLIC)
        .annotate(participant_total=Count('participations', distinct=True))
        .order_by('-created_at')[:6]
    )
    accents = ['coral', 'green', 'blue']
    challenge_cards = [
        {
            'public_id': c.public_id,
            'title': c.title,
            'description': c.description or 'A public challenge ready to join.',
            'participant_total': c.participant_total,
            'accent': accents[i % len(accents)],
        }
        for i, c in enumerate(public_challenges)
    ]

    context = {
        'active_nav': 'friends',
        'profile_user': profile_user,
        'profile_initials': _initials(profile_user.name),
        'profile_bio': profile_user.bio or 'Building a year of small, memorable finish lines.',
        'is_following': is_following,
        'follower_count': follower_count,
        'following_count': following_count,
        'completed_count': completed_count,
        'created_count': created_count,
        'challenge_cards': challenge_cards,
        'earned_badges': [b for b in _user_badges(profile_user) if b['earned']],
    }
    return render(request, 'upcrew/user_profile.html', context)


@login_required
def following(request):
    user = request.user
    following_users = (
        Follow.objects.filter(follower=user)
        .select_related('following')
        .order_by('-created_at')
    )
    accents = ['coral', 'green', 'blue']
    results = [
        {
            'user': f.following,
            'initials': _initials(f.following.name),
            'accent': accents[i % len(accents)],
        }
        for i, f in enumerate(following_users)
    ]
    return render(request, 'upcrew/following.html', {
        'active_nav': 'profile',
        'results': results,
        'following_count': len(results),
    })


@login_required
def followers(request):
    user = request.user
    follower_users = (
        Follow.objects.filter(following=user)
        .select_related('follower')
        .order_by('-created_at')
    )
    following_ids = set(
        Follow.objects.filter(follower=user).values_list('following_id', flat=True)
    )
    accents = ['coral', 'green', 'blue']
    results = [
        {
            'user': f.follower,
            'initials': _initials(f.follower.name),
            'is_following': f.follower_id in following_ids,
            'accent': accents[i % len(accents)],
        }
        for i, f in enumerate(follower_users)
    ]
    return render(request, 'upcrew/followers.html', {
        'active_nav': 'profile',
        'results': results,
        'follower_count': len(results),
    })


@login_required
def follow_toggle(request, username):
    if request.method != 'POST':
        return redirect('user-profile', username=username)

    current_user = request.user
    target_user = get_object_or_404(User, username=username)

    if current_user.id != target_user.id:
        follow, created = Follow.objects.get_or_create(
            follower=current_user,
            following=target_user,
        )
        if not created:
            follow.delete()

    next_url = request.POST.get('next') or f'/users/{username}/'
    return redirect(next_url)


def _challenge_cards(user):
    challenge_ids = _active_participations(user).values_list('challenge_id', flat=True)
    challenges = list(_challenges_for_user(user).filter(id__in=challenge_ids)[:6])

    return _cards_from_challenges(challenges, user)


def _collection_cards(user, collection):
    if collection == 'active':
        challenge_ids = _active_participations(user).values_list('challenge_id', flat=True)
        challenges = _challenges_for_user(user).filter(id__in=challenge_ids)
    elif collection == 'completed':
        challenge_ids = _completed_participations(user).values_list('challenge_id', flat=True)
        challenges = _challenges_for_user(user).filter(id__in=challenge_ids)
    else:
        challenges = _shared_challenges(user)

    return _cards_from_challenges(challenges, user)


def _cards_from_challenges(challenges, user):
    cards = []
    accents = ['coral', 'green', 'blue']

    for index, challenge in enumerate(challenges):
        participations = list(challenge.participations.all())
        user_participation = next(
            (
                participation
                for participation in participations
                if participation.user_id == user.id
            ),
            None,
        )
        completed = sum(
            participation.status == ChallengeParticipation.Status.COMPLETED
            for participation in participations
        )
        total = len(participations) or 1
        progress = user_participation.progress if user_participation else 0
        cards.append(
            {
                'manage_url': 'challenge-update',
                'public_id': challenge.public_id,
                'title': challenge.title,
                'description': challenge.description or 'A fresh challenge is ready to start.',
                'meta': challenge.get_visibility_display(),
                'status': _challenge_status(
                    challenge,
                    participations,
                    user_participation,
                ),
                'progress': progress,
                'metric': _challenge_metric(
                    challenge,
                    completed,
                    total,
                    user_participation,
                ),
                'participants': _participant_label(total),
                'accent': accents[index % len(accents)],
            },
        )

    return cards


def _challenge_counts(user):
    return {
        'active': _active_participations(user).count(),
        'completed': _completed_participations(user).count(),
        'shared': _shared_challenges(user).count(),
    }


def _active_participations(user):
    return ChallengeParticipation.objects.filter(user=user).exclude(
        status__in=[
            ChallengeParticipation.Status.COMPLETED,
            ChallengeParticipation.Status.DECLINED,
        ],
    )


def _completed_participations(user):
    return ChallengeParticipation.objects.filter(
        user=user,
        status=ChallengeParticipation.Status.COMPLETED,
    )


def _challenges_for_user(user):
    return (
        Challenge.objects.filter(Q(creator=user) | Q(participations__user=user))
        .distinct()
        .select_related('creator')
        .prefetch_related('participations')
        .order_by('-created_at')
    )


def _shared_challenges(user):
    return _challenges_for_user(user).exclude(
        visibility=Challenge.Visibility.PRIVATE,
    )


def _explore_card(challenge, index):
    participations = list(challenge.participations.all())
    total = len(participations)
    completed = sum(
        participation.status == ChallengeParticipation.Status.COMPLETED
        for participation in participations
    )
    accents = ['green', 'coral', 'blue']

    return {
        'public_id': challenge.public_id,
        'title': challenge.title,
        'description': challenge.description or 'A public challenge ready to join.',
        'creator_name': challenge.creator.name,
        'creator_initials': _initials(challenge.creator.name),
        'creator_avatar_url': challenge.creator.avatar_url,
        'participants': _participant_label(total),
        'completed': completed,
        'due_label': _due_label(challenge),
        'target_label': _target_label(challenge),
        'accent': accents[index % len(accents)],
    }


def _challenge_status(challenge, participations, user_participation=None):
    if user_participation:
        return user_participation.get_status_display()
    if any(
        participation.status == ChallengeParticipation.Status.COMPLETED
        for participation in participations
    ):
        return 'Completed'
    if challenge.due_at and challenge.due_at.date() < timezone.localdate():
        return 'Past due'
    if participations:
        return 'In progress'
    return 'Ready'


def _challenge_metric(challenge, completed, total, user_participation=None):
    if user_participation and user_participation.result_metric:
        return user_participation.result_metric
    if challenge.target_display:
        return challenge.target_display
    if completed:
        return f'{completed} of {total} complete'
    if challenge.due_at:
        return f'Due {challenge.due_at.strftime("%b %-d")}'
    return 'Open goal'


def _participant_label(total):
    if total <= 1:
        return 'Solo'
    return f'{total} participants'


def _due_label(challenge):
    if not challenge.due_at:
        return 'Open timing'
    if challenge.due_at.date() < timezone.localdate():
        return 'Recently closed'
    return f'Due {challenge.due_at.strftime("%b %-d")}'


def _target_label(challenge):
    if challenge.target_display:
        return challenge.target_display
    return 'Personal goal'


def _recent_wins(user):
    wins = (
        ChallengeParticipation.objects.filter(
            user=user,
            status=ChallengeParticipation.Status.COMPLETED,
        )
        .select_related('challenge')
        .order_by('-completed_at', '-updated_at')[:3]
    )
    return [
        {
            'title': participation.challenge.title,
            'meta': participation.result_metric or 'Completed',
            'public_id': participation.challenge.public_id,
        }
        for participation in wins
    ]


def _initials(name):
    words = [word for word in name.split() if word]
    if not words:
        return 'DC'
    return ''.join(word[0] for word in words[:2]).upper()


def _people_results(user, query):
    if not query:
        return []
    users = (
        User.objects
        .filter(Q(username__icontains=query) | Q(display_name__icontains=query))
        .exclude(username='demo')
        .exclude(id=user.id)[:20]
    )
    following_ids = set(
        Follow.objects.filter(follower=user).values_list('following_id', flat=True)
    )
    accents = ['coral', 'green', 'blue']
    return [
        {
            'user': u,
            'initials': _initials(u.name),
            'is_following': u.id in following_ids,
            'accent': accents[i % len(accents)],
        }
        for i, u in enumerate(users)
    ]


def _following_circle(user):
    follows = (
        Follow.objects.filter(follower=user)
        .select_related('following')
        .order_by('-created_at')[:3]
    )
    if not follows:
        return []

    return [
        {
            'initials': _initials(f.following.name),
            'name': f.following.name,
            'username': f.following.username,
            'avatar_url': f.following.avatar_url,
        }
        for f in follows
    ]


def _user_badges(user):
    earned_slugs = set(
        UserBadge.objects.filter(user=user).values_list('slug', flat=True)
    )

    completed = ChallengeParticipation.objects.filter(
        user=user, status=ChallengeParticipation.Status.COMPLETED,
    ).count()
    joined_others = ChallengeParticipation.objects.filter(
        user=user,
    ).exclude(challenge__creator=user).count()
    created = Challenge.objects.filter(creator=user).count()
    has_public = Challenge.objects.filter(
        creator=user, visibility=Challenge.Visibility.PUBLIC,
    ).exists()

    progress_map = {
        'first_finish': (min(completed, 1), 1),
        'hat_trick':    (min(completed, 3), 3),
        'ten_done':     (min(completed, 10), 10),
        'social':       (min(joined_others, 5), 5),
        'creator':      (min(created, 3), 3),
        'go_public':    (1 if has_public else 0, 1),
    }

    return [
        {
            'slug':        b['slug'],
            'label':       b['label'],
            'description': b['description'],
            'tone':        b['tone'],
            'earned':      b['slug'] in earned_slugs,
            'progress':    progress_map.get(b['slug']),
        }
        for b in BADGE_REGISTRY
    ]


def _current_or_demo_user(request):
    if request.user.is_authenticated:
        return request.user

    user, _created = User.objects.get_or_create(
        username='demo',
        defaults={
            'display_name': 'Demi Carter',
            'bio': 'Building a year of small, memorable finish lines.',
            'email': 'demo@example.com',
        },
    )
    return user
