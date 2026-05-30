from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Challenge, ChallengeParticipation, User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ('Profile', {'fields': ('display_name', 'bio', 'avatar_url')}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Profile', {'fields': ('display_name',)}),
    )
    list_display = ('username', 'email', 'display_name', 'is_staff', 'is_active')


class ChallengeParticipationInline(admin.TabularInline):
    model = ChallengeParticipation
    extra = 0
    autocomplete_fields = ('user', 'invited_by')


@admin.register(Challenge)
class ChallengeAdmin(admin.ModelAdmin):
    list_display = (
        'title',
        'creator',
        'visibility',
        'target_display',
        'created_at',
        'due_at',
    )
    list_filter = ('visibility', 'created_at', 'due_at')
    search_fields = ('title', 'description', 'creator__username', 'creator__email')
    autocomplete_fields = ('creator',)
    readonly_fields = ('public_id', 'created_at', 'updated_at')
    inlines = (ChallengeParticipationInline,)


@admin.register(ChallengeParticipation)
class ChallengeParticipationAdmin(admin.ModelAdmin):
    list_display = (
        'challenge',
        'user',
        'status',
        'progress',
        'completed_at',
        'updated_at',
    )
    list_filter = ('status', 'completed_at', 'created_at')
    search_fields = (
        'challenge__title',
        'user__username',
        'user__email',
        'invited_by__username',
    )
    autocomplete_fields = ('challenge', 'user', 'invited_by')
    readonly_fields = ('created_at', 'updated_at')
