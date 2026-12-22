# Backend

Django REST API for the core scenario: registration, search, service requests, customer confirmation, verified reviews and ratings. There are no web pages yet. All data is fictional.

## Run it

You need Python 3.13 and Docker.

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
docker compose up -d             # PostgreSQL 16 on port 5432
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

Open http://localhost:8000/api/v1/specialists/ to see the demo specialists. The demo accounts are in `directory/management/commands/seed_demo.py`.

## Tests

```bash
python -m pytest
```

Test names contain the test IDs from the Assignment 2 report (`test_t14_...` is T-14).

## Proof of concept

```bash
python -m poc.run_poc          # writes poc/results/summary.txt and trials.csv
python -m poc.measure_search   # first timing for ADR-02
```

## Where the rules are

| File | What it decides |
|---|---|
| `service_requests/workflow.py` | Which status changes are allowed, who can make them, the row lock |
| `reviews/rules.py` | Who may review, one review per request |
| `directory/views.py` | Search and rating calculation |
| `service_requests/views.py` | Who can see a request |

Not built yet: profile editing, complaints, moderation, sign-in limit, city and category lists, the error envelope from `docs/api-design.md`.
