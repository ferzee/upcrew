# Challenges

A mobile-first Django app for creating, sharing, and completing personal challenges.

## Local setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

## Current domain model

- `User`: custom auth user with lightweight profile fields.
- `Challenge`: a bucket-list style goal created by a user.
- `ChallengeParticipation`: connects users to shared challenges and stores invite, progress, completion, and result data.

## Frontend routes

- `/`: mobile-first challenge dashboard.
- `/challenges/new/`: HTML/CSS challenge creation screen.
- `/challenges/active/`: active challenges for the current user.
- `/challenges/completed/`: completed challenges for the current user.
- `/challenges/shared/`: shared and public challenges owned or joined by the current user.
- `/challenges/<public_id>/join/`: start or join a public challenge.
- `/challenges/<public_id>/update/`: update challenge details, progress, results, or delete creator-owned challenges.
- `/explore/`: public challenge feed for discovering other users' challenges.
- `/profile/`: profile, stats, recent wins, and sharing circle.
