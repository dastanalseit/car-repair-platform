"""T-13 to T-15 and part of T-19: the verified-review rule (F-05 to F-07, F-11)."""
import json
import threading
import urllib.error
import urllib.request

import pytest
from django.test import Client

from reviews.models import Review

from .conftest import (
    PASSWORD, STEPS_TO_COMPLETED, client_for, make_request, make_service, make_user, move,
)
from .test_requests import PATHS

GOOD = {"score": 2, "comment": "The repair was finished late."}


def review_url(service_request):
    return f"/api/v1/requests/{service_request.id}/review/"


@pytest.mark.django_db
@pytest.mark.parametrize("status", PATHS)
def test_t13_review_only_after_completion(service, customer, status):
    service_request = move(make_request(service, customer), PATHS[status])
    answer = client_for(customer).post(review_url(service_request), GOOD, format="json")
    assert answer.status_code == (201 if status == "completed" else 409)
    assert Review.objects.count() == (1 if status == "completed" else 0)


@pytest.mark.django_db
def test_t13_other_people_cannot_review(service, customer):
    done = move(make_request(service, customer), STEPS_TO_COMPLETED)
    people = {None: 403, make_user(): 404, service.specialist.user: 403, make_user("administrator"): 404}
    for user, expected in people.items():
        answer = client_for(user).post(review_url(done), GOOD, format="json")
        assert answer.status_code == expected
    assert Review.objects.count() == 0


@pytest.mark.django_db
def test_t14_second_review_is_rejected_even_after_hiding(service, customer):
    done = move(make_request(service, customer), STEPS_TO_COMPLETED)
    client = client_for(customer)
    assert client.post(review_url(done), GOOD, format="json").status_code == 201
    assert client.post(review_url(done), GOOD, format="json").status_code == 409
    Review.objects.update(visibility="hidden")
    assert client.post(review_url(done), GOOD, format="json").status_code == 409
    assert Review.objects.count() == 1


def test_t14_simultaneous_reviews_over_http(live_server, transactional_db):
    """S2: 20 trials, two parallel HTTP calls each, against a running server."""
    service, customer = make_service(), make_user()
    browser = Client()
    browser.login(username=customer.email, password=PASSWORD)
    token = browser.get("/api/v1/auth/csrf/").json()["csrf_token"]
    cookies = "; ".join(f"{name}={morsel.value}" for name, morsel in browser.cookies.items())
    headers = {"Content-Type": "application/json", "Cookie": cookies, "X-CSRFToken": token}

    def send(url, barrier, codes):
        call = urllib.request.Request(url, json.dumps(GOOD).encode(), headers)
        barrier.wait()
        try:
            codes.append(urllib.request.urlopen(call).status)
        except urllib.error.HTTPError as error:
            codes.append(error.code)

    for _ in range(20):
        done = move(make_request(service, customer), STEPS_TO_COMPLETED)
        barrier, codes = threading.Barrier(2), []
        url = live_server.url + review_url(done)
        threads = [threading.Thread(target=send, args=(url, barrier, codes)) for _ in range(2)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        assert sorted(codes) == [201, 409]
        assert Review.objects.filter(request=done).count() == 1


@pytest.mark.django_db
@pytest.mark.parametrize(
    "change,expected",
    [
        ({"score": 1}, 201), ({"score": 5}, 201), ({"score": 0}, 400), ({"score": 6}, 400),
        ({"score": 2.5}, 400), ({"comment": ""}, 400), ({"author": 1}, 400),
        ({"verified_request": True}, 400),
    ],
)
def test_t15_review_input(service, customer, change, expected):
    done = move(make_request(service, customer), STEPS_TO_COMPLETED)
    answer = client_for(customer).post(review_url(done), GOOD | change, format="json")
    assert answer.status_code == expected


@pytest.mark.django_db
def test_t19_public_responses_hide_private_fields(service, customer):
    done = move(make_request(service, customer), STEPS_TO_COMPLETED)
    client_for(customer).post(review_url(done), GOOD, format="json")
    base = f"/api/v1/specialists/{service.specialist_id}/"
    for url in ("/api/v1/specialists/", base, base + "reviews/"):
        text = client_for().get(url).content.decode()
        for private in (done.contact_phone, customer.email, service.specialist.user.email, "password"):
            assert private not in text
