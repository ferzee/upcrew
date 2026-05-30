from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Challenge, ChallengeParticipation, User


class ChallengeModelTests(TestCase):
    def test_user_display_name_is_used_for_string_representation(self):
        user = User.objects.create_user(
            username='alex',
            password='testpass123',
            display_name='Alex Runner',
        )

        self.assertEqual(str(user), 'Alex Runner')
        self.assertEqual(user.name, 'Alex Runner')

    def test_challenge_can_be_shared_and_completed(self):
        creator = User.objects.create_user(username='sam', password='testpass123')
        participant = User.objects.create_user(username='jules', password='testpass123')
        challenge = Challenge.objects.create(
            creator=creator,
            title='Run 5k',
            description='Complete a 5k before the end of the month.',
            visibility=Challenge.Visibility.SHARED,
            target_value=1,
            target_unit='run',
        )

        participation = ChallengeParticipation.objects.create(
            challenge=challenge,
            user=participant,
            invited_by=creator,
            status=ChallengeParticipation.Status.IN_PROGRESS,
        )

        self.assertEqual(challenge.participants.get(), participant)

        participation.status = ChallengeParticipation.Status.COMPLETED
        participation.completed_at = timezone.now()
        participation.result_summary = 'Finished in the park.'
        participation.result_metric = '28:41'
        participation.save()

        participation.refresh_from_db()
        self.assertEqual(participation.status, ChallengeParticipation.Status.COMPLETED)
        self.assertEqual(participation.result_metric, '28:41')

    def test_challenge_string_representation_is_title(self):
        creator = User.objects.create_user(username='mira', password='testpass123')
        challenge = Challenge.objects.create(creator=creator, title='Read 12 books')

        self.assertEqual(str(challenge), 'Read 12 books')

    def test_challenge_target_display_combines_value_and_unit(self):
        creator = User.objects.create_user(username='mira', password='testpass123')
        challenge = Challenge.objects.create(
            creator=creator,
            title='Read before bed',
            target_value=15,
            target_unit='pages',
        )

        self.assertEqual(challenge.target_display, '15 pages')

    def test_participation_can_be_marked_completed(self):
        user = User.objects.create_user(username='demi', password='testpass123')
        challenge = Challenge.objects.create(creator=user, title='Finish a sketch')
        participation = ChallengeParticipation.objects.create(
            challenge=challenge,
            user=user,
            status=ChallengeParticipation.Status.IN_PROGRESS,
            progress=45,
        )

        participation.mark_completed()
        participation.refresh_from_db()

        self.assertEqual(participation.status, ChallengeParticipation.Status.COMPLETED)
        self.assertEqual(participation.progress, 100)
        self.assertIsNotNone(participation.completed_at)


class ChallengeViewTests(TestCase):
    def test_dashboard_renders_mobile_first_frontend(self):
        response = self.client.get(reverse('dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Make today count.')
        self.assertTemplateUsed(response, 'challenges/dashboard.html')

    def test_dashboard_counts_are_zero_without_user_challenges(self):
        response = self.client.get(reverse('dashboard'))

        self.assertEqual(response.context['active_count'], 0)
        self.assertEqual(response.context['completed_count'], 0)
        self.assertEqual(response.context['shared_count'], 0)
        self.assertContains(response, 'No active challenges yet.')
        self.assertNotContains(response, 'Morning 5K streak')

    def test_create_challenge_post_creates_local_demo_challenge(self):
        response = self.client.post(
            reverse('challenge-create'),
            {
                'title': 'Try bouldering',
                'description': 'Book a session and finish one beginner route.',
                'visibility': Challenge.Visibility.SHARED,
                'target_value': '1',
                'target_unit': 'route',
                'due_at': '2026-06-01',
            },
        )

        self.assertRedirects(response, reverse('dashboard'))
        challenge = Challenge.objects.get(title='Try bouldering')

        self.assertEqual(challenge.creator.username, 'demo')
        self.assertEqual(challenge.visibility, Challenge.Visibility.SHARED)
        self.assertTrue(
            ChallengeParticipation.objects.filter(
                challenge=challenge,
                user=challenge.creator,
                status=ChallengeParticipation.Status.IN_PROGRESS,
            ).exists(),
        )

    def test_profile_renders_user_stats(self):
        user = User.objects.create_user(
            username='demi',
            password='testpass123',
            display_name='Demi Carter',
        )
        challenge = Challenge.objects.create(
            creator=user,
            title='Swim before work',
            visibility=Challenge.Visibility.SHARED,
        )
        ChallengeParticipation.objects.create(
            challenge=challenge,
            user=user,
            status=ChallengeParticipation.Status.COMPLETED,
            completed_at=timezone.now(),
            result_metric='800 m',
        )
        self.client.force_login(user)

        response = self.client.get(reverse('profile'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Demi Carter')
        self.assertContains(response, 'Swim before work')
        self.assertContains(response, 'complete challenges')
        self.assertTemplateUsed(response, 'challenges/profile.html')

    def test_explore_only_renders_public_challenges(self):
        creator = User.objects.create_user(username='mira', password='testpass123')
        Challenge.objects.create(
            creator=creator,
            title='Public park cleanup',
            description='Fill one bag and log the result.',
            visibility=Challenge.Visibility.PUBLIC,
        )
        Challenge.objects.create(
            creator=creator,
            title='Private journal streak',
            visibility=Challenge.Visibility.PRIVATE,
        )
        Challenge.objects.create(
            creator=creator,
            title='Shared book club sprint',
            visibility=Challenge.Visibility.SHARED,
        )

        response = self.client.get(reverse('explore'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Public park cleanup')
        self.assertNotContains(response, 'Private journal streak')
        self.assertNotContains(response, 'Shared book club sprint')
        self.assertTemplateUsed(response, 'challenges/explore.html')

    def test_explore_renders_public_starter_challenges(self):
        response = self.client.get(reverse('explore'))

        self.assertContains(response, 'Morning 5K streak')
        self.assertContains(response, 'Cook a new recipe')
        self.assertContains(response, 'Read 30 pages')
        self.assertContains(response, '3 runs')
        self.assertContains(response, '1 recipe')
        self.assertContains(response, '30 pages')
        self.assertContains(response, 'Start this challenge')

    def test_explore_filter_chips_link_to_filtered_views(self):
        response = self.client.get(reverse('explore'))

        self.assertContains(response, 'href="/explore/?filter=fresh"')
        self.assertContains(response, 'href="/explore/?filter=shared"')

    def test_explore_fresh_filter_shows_public_challenges_without_participants(self):
        creator = User.objects.create_user(username='mira', password='testpass123')
        participant = User.objects.create_user(username='jules', password='testpass123')
        fresh_challenge = Challenge.objects.create(
            creator=creator,
            title='Fresh public challenge',
            visibility=Challenge.Visibility.PUBLIC,
        )
        joined_challenge = Challenge.objects.create(
            creator=creator,
            title='Already joined challenge',
            visibility=Challenge.Visibility.PUBLIC,
        )
        ChallengeParticipation.objects.create(
            challenge=joined_challenge,
            user=participant,
            status=ChallengeParticipation.Status.IN_PROGRESS,
        )

        response = self.client.get(f'{reverse("explore")}?filter=fresh')

        self.assertEqual(response.context['active_filter'], 'fresh')
        self.assertContains(response, fresh_challenge.title)
        self.assertNotContains(response, joined_challenge.title)

    def test_explore_shared_filter_shows_public_challenges_with_participants(self):
        creator = User.objects.create_user(username='mira', password='testpass123')
        participant = User.objects.create_user(username='jules', password='testpass123')
        fresh_challenge = Challenge.objects.create(
            creator=creator,
            title='Fresh public challenge',
            visibility=Challenge.Visibility.PUBLIC,
        )
        joined_challenge = Challenge.objects.create(
            creator=creator,
            title='Already joined challenge',
            visibility=Challenge.Visibility.PUBLIC,
        )
        ChallengeParticipation.objects.create(
            challenge=joined_challenge,
            user=participant,
            status=ChallengeParticipation.Status.IN_PROGRESS,
        )

        response = self.client.get(f'{reverse("explore")}?filter=shared')

        self.assertEqual(response.context['active_filter'], 'shared')
        self.assertContains(response, joined_challenge.title)
        self.assertNotContains(response, fresh_challenge.title)

    def test_explore_excludes_logged_in_users_own_public_challenges(self):
        current_user = User.objects.create_user(username='demi', password='testpass123')
        other_user = User.objects.create_user(username='mira', password='testpass123')
        Challenge.objects.create(
            creator=current_user,
            title='My public challenge',
            visibility=Challenge.Visibility.PUBLIC,
        )
        Challenge.objects.create(
            creator=other_user,
            title='Someone else public challenge',
            visibility=Challenge.Visibility.PUBLIC,
        )
        self.client.force_login(current_user)

        response = self.client.get(reverse('explore'))

        self.assertContains(response, 'Someone else public challenge')
        self.assertNotContains(response, 'My public challenge')

    def test_join_public_starter_challenge_creates_active_participation(self):
        challenge = Challenge.objects.get(title='Cook a new recipe')

        response = self.client.post(reverse('challenge-join', args=[challenge.public_id]))

        self.assertRedirects(
            response,
            reverse('challenge-update', args=[challenge.public_id]),
        )
        demo_user = User.objects.get(username='demo')
        participation = ChallengeParticipation.objects.get(
            challenge=challenge,
            user=demo_user,
        )
        self.assertEqual(participation.status, ChallengeParticipation.Status.IN_PROGRESS)

    def test_challenge_collection_pages_filter_by_active_completed_and_shared(self):
        user = User.objects.create_user(username='demi', password='testpass123')
        other_user = User.objects.create_user(username='mira', password='testpass123')
        active_private = Challenge.objects.create(
            creator=user,
            title='Active private reset',
            visibility=Challenge.Visibility.PRIVATE,
        )
        active_shared = Challenge.objects.create(
            creator=user,
            title='Active shared dinner',
            visibility=Challenge.Visibility.SHARED,
        )
        completed_shared = Challenge.objects.create(
            creator=user,
            title='Completed shared run',
            visibility=Challenge.Visibility.PUBLIC,
        )
        Challenge.objects.create(
            creator=other_user,
            title='Other user public challenge',
            visibility=Challenge.Visibility.PUBLIC,
        )
        ChallengeParticipation.objects.create(
            challenge=active_private,
            user=user,
            status=ChallengeParticipation.Status.IN_PROGRESS,
            progress=25,
        )
        ChallengeParticipation.objects.create(
            challenge=active_shared,
            user=user,
            status=ChallengeParticipation.Status.IN_PROGRESS,
            progress=50,
        )
        ChallengeParticipation.objects.create(
            challenge=completed_shared,
            user=user,
            status=ChallengeParticipation.Status.COMPLETED,
            progress=100,
            completed_at=timezone.now(),
        )
        self.client.force_login(user)

        active_response = self.client.get(reverse('challenge-list-active'))
        completed_response = self.client.get(reverse('challenge-list-completed'))
        shared_response = self.client.get(reverse('challenge-list-shared'))

        self.assertContains(active_response, 'Active private reset')
        self.assertContains(active_response, 'Active shared dinner')
        self.assertNotContains(active_response, 'Completed shared run')

        self.assertContains(completed_response, 'Completed shared run')
        self.assertNotContains(completed_response, 'Active private reset')

        self.assertContains(shared_response, 'Active shared dinner')
        self.assertContains(shared_response, 'Completed shared run')
        self.assertNotContains(shared_response, 'Active private reset')
        self.assertNotContains(shared_response, 'Other user public challenge')

    def test_dashboard_stats_link_to_filtered_challenge_lists(self):
        response = self.client.get(reverse('dashboard'))

        self.assertContains(response, reverse('challenge-list-active'))
        self.assertContains(response, reverse('challenge-list-completed'))
        self.assertContains(response, reverse('challenge-list-shared'))

    def test_challenge_update_allows_progress_changes(self):
        creator = User.objects.create_user(username='mira', password='testpass123')
        participant = User.objects.create_user(username='demi', password='testpass123')
        challenge = Challenge.objects.create(
            creator=creator,
            title='Practice guitar',
            visibility=Challenge.Visibility.SHARED,
        )
        participation = ChallengeParticipation.objects.create(
            challenge=challenge,
            user=participant,
            status=ChallengeParticipation.Status.IN_PROGRESS,
            progress=10,
        )
        self.client.force_login(participant)

        response = self.client.post(
            reverse('challenge-update', args=[challenge.public_id]),
            {
                'action': 'save_progress',
                'status': ChallengeParticipation.Status.IN_PROGRESS,
                'progress': '55',
                'result_metric': '22 minutes',
                'result_summary': 'Practiced two chord changes.',
            },
        )

        self.assertRedirects(response, reverse('dashboard'))
        participation.refresh_from_db()
        self.assertEqual(participation.progress, 55)
        self.assertEqual(participation.result_metric, '22 minutes')

    def test_completed_progress_is_marked_at_one_hundred(self):
        creator = User.objects.create_user(username='demi', password='testpass123')
        challenge = Challenge.objects.create(
            creator=creator,
            title='Finish a sketch',
        )
        participation = ChallengeParticipation.objects.create(
            challenge=challenge,
            user=creator,
            status=ChallengeParticipation.Status.IN_PROGRESS,
            progress=40,
        )
        self.client.force_login(creator)

        response = self.client.post(
            reverse('challenge-update', args=[challenge.public_id]),
            {
                'action': 'save_progress',
                'status': ChallengeParticipation.Status.COMPLETED,
                'progress': '40',
                'result_metric': '1 drawing',
                'result_summary': 'Done.',
            },
        )

        self.assertRedirects(response, reverse('dashboard'))
        participation.refresh_from_db()
        self.assertEqual(participation.progress, 100)
        self.assertIsNotNone(participation.completed_at)

    def test_mark_done_button_completes_challenge(self):
        creator = User.objects.create_user(username='demi', password='testpass123')
        challenge = Challenge.objects.create(
            creator=creator,
            title='Finish a sketch',
        )
        participation = ChallengeParticipation.objects.create(
            challenge=challenge,
            user=creator,
            status=ChallengeParticipation.Status.IN_PROGRESS,
            progress=40,
        )
        self.client.force_login(creator)

        response = self.client.post(
            reverse('challenge-update', args=[challenge.public_id]),
            {
                'action': 'mark_done',
                'status': ChallengeParticipation.Status.IN_PROGRESS,
                'progress': '40',
                'result_metric': '1 drawing',
                'result_summary': 'Done with the final shading.',
            },
        )

        self.assertRedirects(response, reverse('challenge-list-completed'))
        participation.refresh_from_db()
        self.assertEqual(participation.status, ChallengeParticipation.Status.COMPLETED)
        self.assertEqual(participation.progress, 100)
        self.assertEqual(participation.result_metric, '1 drawing')
        self.assertEqual(participation.result_summary, 'Done with the final shading.')
        self.assertIsNotNone(participation.completed_at)

    def test_creator_can_update_challenge_details(self):
        creator = User.objects.create_user(username='demi', password='testpass123')
        challenge = Challenge.objects.create(
            creator=creator,
            title='Old challenge title',
            visibility=Challenge.Visibility.PRIVATE,
        )
        ChallengeParticipation.objects.create(challenge=challenge, user=creator)
        self.client.force_login(creator)

        response = self.client.post(
            reverse('challenge-update', args=[challenge.public_id]),
            {
                'action': 'save_challenge',
                'title': 'Updated challenge title',
                'description': 'Now with a clearer finish line.',
                'visibility': Challenge.Visibility.PUBLIC,
                'target_value': '5',
                'target_unit': 'days',
                'due_at': '2026-07-15',
            },
        )

        self.assertRedirects(response, reverse('dashboard'))
        challenge.refresh_from_db()
        self.assertEqual(challenge.title, 'Updated challenge title')
        self.assertEqual(challenge.visibility, Challenge.Visibility.PUBLIC)
        self.assertEqual(challenge.target_value, 5)
        self.assertEqual(challenge.target_unit, 'days')
        self.assertEqual(challenge.due_at.date().isoformat(), '2026-07-15')

    def test_update_page_renders_delete_confirmation_dialog(self):
        creator = User.objects.create_user(username='demi', password='testpass123')
        challenge = Challenge.objects.create(
            creator=creator,
            title='Temporary challenge',
        )
        ChallengeParticipation.objects.create(challenge=challenge, user=creator)
        self.client.force_login(creator)

        response = self.client.get(reverse('challenge-update', args=[challenge.public_id]))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'aria-label="Mark done"')
        self.assertContains(response, 'aria-label="Save progress"')
        self.assertContains(response, 'delete-confirm-dialog')
        self.assertContains(response, 'Delete this challenge?')
        self.assertContains(response, 'Keep challenge')

    def test_creator_can_delete_challenge(self):
        creator = User.objects.create_user(username='demi', password='testpass123')
        challenge = Challenge.objects.create(
            creator=creator,
            title='Accidental challenge',
        )
        ChallengeParticipation.objects.create(challenge=challenge, user=creator)
        self.client.force_login(creator)

        response = self.client.post(
            reverse('challenge-update', args=[challenge.public_id]),
            {'action': 'delete'},
        )

        self.assertRedirects(response, reverse('dashboard'))
        self.assertFalse(Challenge.objects.filter(pk=challenge.pk).exists())

    def test_non_creator_cannot_delete_challenge(self):
        creator = User.objects.create_user(username='mira', password='testpass123')
        participant = User.objects.create_user(username='demi', password='testpass123')
        challenge = Challenge.objects.create(
            creator=creator,
            title='Shared challenge',
        )
        ChallengeParticipation.objects.create(
            challenge=challenge,
            user=participant,
            status=ChallengeParticipation.Status.IN_PROGRESS,
        )
        self.client.force_login(participant)

        response = self.client.post(
            reverse('challenge-update', args=[challenge.public_id]),
            {'action': 'delete'},
        )

        self.assertEqual(response.status_code, 403)
        self.assertTrue(Challenge.objects.filter(pk=challenge.pk).exists())
