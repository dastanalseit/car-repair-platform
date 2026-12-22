"""The core scenario from search to rating, through the API with real sessions."""
import pytest
from rest_framework.test import APIClient

from .conftest import PASSWORD, make_service

pytestmark = pytest.mark.django_db
API = "/api/v1/"


def test_core_scenario():
    service = make_service()
    customer, specialist = APIClient(), APIClient()
    form = {"email": "driver@example.com", "password": PASSWORD, "display_name": "Driver"}
    customer.post(API + "auth/register/", form | {"role": "customer"}, format="json")
    customer.post(API + "auth/login/", form, format="json")
    specialist.post(
        API + "auth/login/",
        {"email": service.specialist.user.email, "password": PASSWORD}, format="json",
    )

    found = customer.get(API + "specialists/", {"city_id": service.specialist.city_id}).data["results"][0]
    assert found["rating"] is None
    created = customer.post(
        API + "requests/",
        {
            "specialist_service_id": found["services"][0]["id"], "vehicle_make": "Toyota",
            "vehicle_model": "Corolla", "contact_phone": "+77000000000",
            "problem_description": "The left headlight does not turn on.",
        },
        format="json",
    ).data
    request_url = f"{API}requests/{created['id']}/"
    for client, action in [
        (specialist, "accept"), (specialist, "start"), (specialist, "submit_completion"),
        (customer, "confirm_completion"),
    ]:
        assert client.post(request_url + "actions/", {"action": action}, format="json").status_code == 200
    review = {"score": 4, "comment": "The headlight works again."}
    assert customer.post(request_url + "review/", review, format="json").status_code == 201

    found = customer.get(f"{API}specialists/{found['id']}/").data
    assert (found["rating"], found["review_count"]) == ("4.0", 1)
    assert len(customer.get(request_url + "history/").data) == 5
