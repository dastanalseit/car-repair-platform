"""First timing of the search endpoint for ADR-02 (one user, no network).

This is an early check of the design, not the S5 load test.
Run from backend/:  python -m poc.measure_search
Everything is created inside one transaction and rolled back at the end.
"""
import os
import statistics
import time
from pathlib import Path

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.db import connection, transaction  # noqa: E402
from django.utils import timezone  # noqa: E402
from rest_framework.test import APIClient  # noqa: E402

from accounts.models import User  # noqa: E402
from directory.models import City, ServiceCategory, SpecialistProfile, SpecialistService  # noqa: E402
from reviews.models import Review  # noqa: E402
from service_requests.models import ServiceRequest  # noqa: E402

PROFILES, REVIEWS_EACH, CITIES, CALLS = 1000, 10, 5, 100

with transaction.atomic():
    customer = User.objects.create_user("load@example.com", "x", display_name="Load")
    cities = [City.objects.create(name=f"City {i}") for i in range(CITIES)]
    category = ServiceCategory.objects.create(name="Load category")
    users = User.objects.bulk_create(
        User(username=f"s{i}", email=f"s{i}@load.example", role="specialist") for i in range(PROFILES)
    )
    profiles = SpecialistProfile.objects.bulk_create(
        SpecialistProfile(user=u, city=cities[i % CITIES], public_name=f"S{i}", is_published=True)
        for i, u in enumerate(users)
    )
    services = SpecialistService.objects.bulk_create(
        SpecialistService(specialist=p, category=category) for p in profiles
    )
    done = ServiceRequest.objects.bulk_create(
        ServiceRequest(customer=customer, specialist_service=s, vehicle_make="A", vehicle_model="B",
                       problem_description="Load", contact_phone="+77000000000",
                       status="completed", confirmed_at=timezone.now())
        for s in services for _ in range(REVIEWS_EACH)
    )
    Review.objects.bulk_create(
        Review(request=r, score=i % 5 + 1, comment="Load") for i, r in enumerate(done)
    )
    with connection.cursor() as cursor:
        cursor.execute("ANALYZE")
    client = APIClient()
    lines = [f"{PROFILES} profiles, {len(done)} reviews, {CALLS} calls each, one user, no network"]
    for name, params in [
        ("all profiles", {}),
        ("city and service", {"city_id": cities[0].id, "service_category_id": category.id}),
    ]:
        times = []
        for _ in range(CALLS + 20):
            started = time.perf_counter()
            assert client.get("/api/v1/specialists/", params, HTTP_HOST="localhost").status_code == 200
            times.append((time.perf_counter() - started) * 1000)
        times = times[20:]
        lines.append(f"{name}: median {statistics.median(times):.0f} ms, "
                     f"95th percentile {statistics.quantiles(times, n=20)[18]:.0f} ms")
    text = "\n".join(lines) + "\n"
    transaction.set_rollback(True)

(Path(__file__).parent / "results" / "search-timing.txt").write_text(text)
print(text)
