"""Shared fictional test data."""
import itertools

import pytest
from rest_framework.test import APIClient

from accounts.models import User
from directory.models import City, ServiceCategory, SpecialistProfile, SpecialistService
from reviews.models import Review
from service_requests import workflow

PASSWORD = "test-pass-2026"
STEPS_TO_COMPLETED = [
    ("specialist", "accept"),
    ("specialist", "start"),
    ("specialist", "submit_completion"),
    ("customer", "confirm_completion"),
]
numbers = itertools.count(1)


def make_user(role="customer"):
    n = next(numbers)
    return User.objects.create_user(
        email=f"{role}{n}@example.com", password=PASSWORD, display_name=f"{role} {n}", role=role
    )


def make_service(city="Almaty", category="Auto electrical repair", published=True):
    user = make_user("specialist")
    profile = SpecialistProfile.objects.create(
        user=user,
        city=City.objects.get_or_create(name=city)[0],
        public_name=user.display_name,
        is_published=published,
    )
    return SpecialistService.objects.create(
        specialist=profile, category=ServiceCategory.objects.get_or_create(name=category)[0]
    )


def make_request(service, customer):
    return workflow.create_request(
        customer,
        specialist_service=service,
        vehicle_make="Toyota",
        vehicle_model="Corolla",
        problem_description="The left headlight does not turn on.",
        contact_phone="+77000000000",
    )


def move(service_request, steps):
    people = {
        "customer": service_request.customer,
        "specialist": service_request.specialist_service.specialist.user,
    }
    for who, action in steps:
        service_request = workflow.change_status(
            service_request.id, people[who], action, reason="Test reason"
        )
    return service_request


def add_reviews(service, scores):
    reviews = []
    for score in scores:
        done = move(make_request(service, make_user()), STEPS_TO_COMPLETED)
        reviews.append(Review.objects.create(request=done, score=score, comment="Work was done."))
    return reviews


def client_for(user=None):
    client = APIClient()
    if user is not None:
        client.force_authenticate(user)
    return client


@pytest.fixture
def service(db):
    return make_service()


@pytest.fixture
def customer(db):
    return make_user()
