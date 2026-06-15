import uuid

from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import F, Q
from django.utils import timezone


class User(AbstractUser):
    display_name = models.CharField(max_length=120, blank=True)
    bio = models.TextField(blank=True)
    avatar_url = models.URLField(blank=True)
    dark_mode = models.BooleanField(default=False)

    @property
    def name(self):
        return self.display_name or self.get_full_name() or self.username

    @property
    def initials(self):
        words = [w for w in self.name.split() if w]
        if not words:
            return '?'
        return ''.join(w[0] for w in words[:2]).upper()

    def __str__(self):
        return self.name


class Challenge(models.Model):
    class Visibility(models.TextChoices):
        PRIVATE = 'private', 'Private'
        SHARED = 'shared', 'Shared'
        PUBLIC = 'public', 'Public'

    creator = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='created_challenges',
    )
    public_id = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    title = models.CharField(max_length=160)
    description = models.TextField(blank=True)
    visibility = models.CharField(
        max_length=20,
        choices=Visibility.choices,
        default=Visibility.PRIVATE,
    )
    target_value = models.PositiveIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1)],
    )
    target_unit = models.CharField(max_length=40, blank=True, default='times')
    start_at = models.DateTimeField(null=True, blank=True)
    due_at = models.DateTimeField(null=True, blank=True)
    participants = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        through='ChallengeParticipation',
        through_fields=('challenge', 'user'),
        related_name='shared_challenges',
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['creator', '-created_at']),
            models.Index(fields=['visibility', '-created_at']),
        ]
        constraints = [
            models.CheckConstraint(
                check=(
                    Q(start_at__isnull=True)
                    | Q(due_at__isnull=True)
                    | Q(due_at__gte=F('start_at'))
                ),
                name='challenge_due_after_start',
            ),
        ]

    def __str__(self):
        return self.title

    @property
    def target_display(self):
        if not self.target_value:
            return ''
        unit = self.target_unit.strip() or 'times'
        return f'{self.target_value} {unit}'


class ChallengeParticipation(models.Model):
    class Status(models.TextChoices):
        INVITED = 'invited', 'Invited'
        ACCEPTED = 'accepted', 'Accepted'
        IN_PROGRESS = 'in_progress', 'In progress'
        COMPLETED = 'completed', 'Completed'
        DECLINED = 'declined', 'Declined'

    challenge = models.ForeignKey(
        Challenge,
        on_delete=models.CASCADE,
        related_name='participations',
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='challenge_participations',
    )
    invited_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='sent_challenge_invites',
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.INVITED,
    )
    progress = models.PositiveSmallIntegerField(
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    result_summary = models.TextField(blank=True)
    result_metric = models.CharField(max_length=120, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['challenge', 'user']
        constraints = [
            models.UniqueConstraint(
                fields=['challenge', 'user'],
                name='unique_challenge_participant',
            ),
        ]
        indexes = [
            models.Index(fields=['user', 'status']),
            models.Index(fields=['challenge', 'status']),
        ]

    def __str__(self):
        return f'{self.user} in {self.challenge} ({self.get_status_display()})'

    def mark_completed(self, save=True):
        self.status = self.Status.COMPLETED
        self.progress = 100
        if not self.completed_at:
            self.completed_at = timezone.now()

        if save:
            self.save(
                update_fields=[
                    'status',
                    'progress',
                    'result_metric',
                    'result_summary',
                    'completed_at',
                    'updated_at',
                ],
            )

        return self


class UserBadge(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='earned_badges',
    )
    slug = models.CharField(max_length=60)
    awarded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['user', 'slug'], name='unique_user_badge'),
        ]
        ordering = ['awarded_at']

    def __str__(self):
        return f'{self.user} — {self.slug}'


class Follow(models.Model):
    follower = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='following',
    )
    following = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='followers',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['follower', 'following'],
                name='unique_follow',
            ),
        ]
        indexes = [
            models.Index(fields=['follower', '-created_at']),
            models.Index(fields=['following', '-created_at']),
        ]

    def __str__(self):
        return f'{self.follower} → {self.following}'
