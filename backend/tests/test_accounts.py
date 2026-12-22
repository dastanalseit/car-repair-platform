"""T-01 to T-03: registration, sign-in, sign-out, CSRF (F-01)."""
import pytest
from rest_framework.test import APIClient

from accounts.models import User

from .conftest import PASSWORD, make_user

pytestmark = pytest.mark.django_db
API = "/api/v1/auth/"
FORM = {"email": "new@example.com", "password": PASSWORD, "display_name": "New", "role": "customer"}


@pytest.mark.parametrize("role", ["customer", "specialist"])
def test_t01_public_roles_can_register(role):
    answer = APIClient().post(API + "register/", FORM | {"role": role}, format="json")
    assert answer.status_code == 201
    assert "password" not in answer.data
    assert User.objects.get().password.startswith("pbkdf2_sha256$")


def test_t01_duplicate_email_in_capitals_is_rejected():
    client = APIClient()
    client.post(API + "register/", FORM, format="json")
    answer = client.post(API + "register/", FORM | {"email": "NEW@example.com"}, format="json")
    assert answer.status_code == 400
    assert User.objects.count() == 1


@pytest.mark.parametrize("extra", [{"role": "administrator"}, {"is_staff": True}])
def test_t02_administrator_cannot_register(extra):
    answer = APIClient().post(API + "register/", FORM | extra, format="json")
    assert answer.status_code == 400
    assert User.objects.count() == 0


def test_t03_sign_in_and_sign_out():
    user = make_user()
    client = APIClient()
    wrong = client.post(API + "login/", {"email": user.email, "password": "wrong"}, format="json")
    assert wrong.status_code == 400
    right = client.post(API + "login/", {"email": user.email, "password": PASSWORD}, format="json")
    assert right.status_code == 200
    assert client.get(API + "me/").status_code == 200
    assert client.post(API + "logout/").status_code == 204
    assert client.get(API + "me/").status_code == 403


def test_t03_post_without_csrf_token_is_rejected():
    user = make_user()
    client = APIClient(enforce_csrf_checks=True)
    data = {"email": user.email, "password": PASSWORD}
    assert client.post(API + "login/", data, format="json").status_code == 403
    token = client.get(API + "csrf/").data["csrf_token"]
    answer = client.post(API + "login/", data, format="json", HTTP_X_CSRFTOKEN=token)
    assert answer.status_code == 200
