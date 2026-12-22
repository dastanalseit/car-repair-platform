"""Accept and cancel at the same time through the real workflow (NFR-04)."""
import threading

import pytest
from django.db import connection
from rest_framework.exceptions import APIException

from service_requests import workflow

from .conftest import make_request, make_service, make_user


@pytest.mark.django_db(transaction=True)
def test_t11_simultaneous_accept_and_cancel():
    service, customer = make_service(), make_user()
    for _ in range(20):
        service_request = make_request(service, customer)
        barrier, results = threading.Barrier(2), []

        def act(user, action):
            connection.ensure_connection()
            barrier.wait()
            try:
                workflow.change_status(service_request.id, user, action)
                results.append("saved")
            except APIException:
                results.append("rejected")
            finally:
                connection.close()

        threads = [
            threading.Thread(target=act, args=(service.specialist.user, "accept")),
            threading.Thread(target=act, args=(customer, "cancel")),
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        assert sorted(results) == ["rejected", "saved"]
        assert service_request.events.count() == 2
