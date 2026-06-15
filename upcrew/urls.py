from django.contrib.auth.views import LoginView, LogoutView, PasswordChangeView
from django.urls import path

from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('upcrew/new/', views.challenge_create, name='challenge-create'),
    path(
        'upcrew/active/',
        views.challenge_collection,
        {'collection': 'active'},
        name='challenge-list-active',
    ),
    path(
        'upcrew/completed/',
        views.challenge_collection,
        {'collection': 'completed'},
        name='challenge-list-completed',
    ),
    path(
        'upcrew/shared/',
        views.challenge_collection,
        {'collection': 'shared'},
        name='challenge-list-shared',
    ),
    path(
        'upcrew/<uuid:public_id>/update/',
        views.challenge_update,
        name='challenge-update',
    ),
    path(
        'upcrew/<uuid:public_id>/join/',
        views.challenge_join,
        name='challenge-join',
    ),
    path('explore/', views.explore, name='explore'),
    path('explore/results/', views.explore_results, name='explore-results'),
    path('profile/', views.profile, name='profile'),
    path('profile/edit/', views.profile_edit, name='profile-edit'),
    path('feed/', views.feed, name='feed'),
    path('people/', views.people_search, name='people-search'),
    path('people/results/', views.people_search_results, name='people-search-results'),
    path('users/<str:username>/', views.user_profile, name='user-profile'),
    path('settings/', views.settings_page, name='settings'),
    path('settings/delete/', views.account_delete, name='account-delete'),
    path('settings/password/', PasswordChangeView.as_view(
        template_name='upcrew/password_change.html',
        success_url='/settings/',
    ), name='password-change'),
    path('following/', views.following, name='following'),
    path('followers/', views.followers, name='followers'),
    path('users/<str:username>/follow/', views.follow_toggle, name='follow-toggle'),
    path('logout/', LogoutView.as_view(next_page='/'), name='logout'),
    path('signup/', views.signup, name='signup'),
    path('login/', LoginView.as_view(template_name='upcrew/login.html', next_page='dashboard'), name='login'),
]
