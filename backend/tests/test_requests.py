"""T-08 to T-12: requests, access and the status workflow (F-03, F-04)."""
import pytest

from service_requests.models import RequestStatusEvent, ServiceRequest
from service_requests.workflow import ACTIONS, TRANSITIONS

from .conftest import STEPS_TO_COMPLETED, client_for, make_request, make_service, make_user, move

pytestmark = pytest.mark.django_db
URL = "/api/v1/requests/"
S, C = "specialist", "customer"
# How to bring a new request to each status.
PATHS = {
    "new": [],
    "accepted": [(S, "accept")],
    "declined": [(S, "decline")],
    "cancelled": [(C, "cancel")],
    "in_progress": STEPS_TO_COMPLETED[:2],
    "awaiting_confirmation": STEPS_TO_COMPLETED[:3],
    "completion_disputed": STEPS_TO_COMPLETED[:3] + [(C, "dispute_completion")],
    "completed": STEPS_TO_COMPLETED,
}
ALLOWED = [(a, s, who) for (a, s), rule in TRANSITIONS.items() for who in sorted(rule[0])]
FORBIDDEN = [
    (action, status, who)
    for status in PATHS
    for action in ACTIONS
    for who in (C, S)
    if (action, status, who) not in ALLOWED
]


def person(service_request, who):
    if who == C:
        return service_request.customer
    return service_request.specialist_service.specialist.user


def test_t08_create_request(service, customer):
    form = {
        "specialist_service_id": service.id,
        "vehicle_make": "Toyota",
        "vehicle_model": "Corolla",
        "problem_description": "The left headlight does not turn on.",
        "contact_phone": "+77000000000",
    }
    created = client_for(customer).post(URL, form, format="json")
    assert created.status_code == 201
    assert created.data["status"] == "new"
    for user in (customer, service.specialist.user):
        assert [r["id"] for r in client_for(user).get(URL).data["results"]] == [created.data["id"]]

    del form["contact_phone"]
    assert client_for(customer).post(URL, form, format="json").status_code == 400
    assert ServiceRequest.objects.count() == 1


@pytest.mark.parametrize("who", ["anonymous", "other customer", "other specialist"])
def test_t09_strangers_cannot_read_or_change_a_request(service, customer, who):
    service_request = make_request(service, customer)
    stranger = {
        "anonymous": lambda: None,
        "other customer": make_user,
        "other specialist": lambda: make_service().specialist.user,
    }[who]()
    client = client_for(stranger)
    expected = 403 if stranger is None else 404
    base = f"{URL}{service_request.id}/"
    assert client.get(base).status_code == expected
    assert client.get(base + "history/").status_code == expected
    assert client.post(base + "actions/", {"action": "accept"}, format="json").status_code == expected
    review = {"score": 5, "comment": "Forged review text."}
    assert client.post(base + "review/", review, format="json").status_code == expected
    if stranger is not None:
        assert client.get(URL).data["results"] == []
    service_request.refresh_from_db()
    assert service_request.status == "new"


@pytest.mark.parametrize("action,status,who", ALLOWED)
def test_t10_allowed_transition(service, customer, action, status, who):
    service_request = move(make_request(service, customer), PATHS[status])
    before = service_request.events.count()
    answer = client_for(person(service_request, who)).post(
        f"{URL}{service_request.id}/actions/", {"action": action, "reason": "A reason"}, format="json"
    )
    expected = TRANSITIONS[(action, status)][1]
    assert answer.status_code == 200
    assert answer.data["status"] == expected
    last = service_request.events.last()
    assert service_request.events.count() == before + 1
    assert (last.from_status, last.to_status) == (status, expected)
    assert last.actor == person(service_request, who)


@pytest.mark.parametrize("action,status,who", FORBIDDEN)
def test_t11_forbidden_transition_changes_nothing(service, customer, action, status, who):
    service_request = move(make_request(service, customer), PATHS[status])
    before = RequestStatusEvent.objects.count()
    answer = client_for(person(service_request, who)).post(
        f"{URL}{service_request.id}/actions/", {"action": action, "reason": "A reason"}, format="json"
    )
    assert answer.status_code in (403, 409)
    service_request.refresh_from_db()
    assert service_request.status == status
    assert RequestStatusEvent.objects.count() == before


@pytest.mark.parametrize(
    "action,status,who",
    [(a, s, sorted(rule[0])[0]) for (a, s), rule in TRANSITIONS.items() if rule[2]],
)
def test_t11_missing_reason_is_rejected(service, customer, action, status, who):
    service_request = move(make_request(service, customer), PATHS[status])
    answer = client_for(person(service_request, who)).post(
        f"{URL}{service_request.id}/actions/", {"action": action}, format="json"
    )
    assert answer.status_code == 400


def test_t12_only_the_customer_confirms(service, customer):
    service_request = move(make_request(service, customer), PATHS["awaiting_confirmation"])
    url = f"{URL}{service_request.id}/actions/"
    confirm = {"action": "confirm_completion"}
    administrator = make_user("administrator")
    assert client_for(service.specialist.user).post(url, confirm, format="json").status_code == 403
    assert client_for(administrator).post(url, confirm, format="json").status_code == 404
    answer = client_for(customer).post(url, confirm, format="json")
    assert answer.status_code == 200
    assert answer.data["confirmed_at"] is not None
