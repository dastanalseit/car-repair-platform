"""The status workflow. Every status change in the system goes through change_status()."""
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from config.errors import InvalidTransition

from .models import RequestStatusEvent, ServiceRequest

CUSTOMER = "customer"
SPECIALIST = "specialist"

# (action, current status): (who may do it, next status, is a reason required)
TRANSITIONS = {
    ("accept", "new"): ({SPECIALIST}, "accepted", False),
    ("decline", "new"): ({SPECIALIST}, "declined", True),
    ("cancel", "new"): ({CUSTOMER}, "cancelled", False),
    ("cancel", "accepted"): ({CUSTOMER, SPECIALIST}, "cancelled", True),
    ("start", "accepted"): ({SPECIALIST}, "in_progress", False),
    ("submit_completion", "in_progress"): ({SPECIALIST}, "awaiting_confirmation", False),
    ("confirm_completion", "awaiting_confirmation"): ({CUSTOMER}, "completed", False),
    ("dispute_completion", "awaiting_confirmation"): ({CUSTOMER}, "completion_disputed", True),
    ("resume", "completion_disputed"): ({SPECIALIST}, "in_progress", False),
    ("confirm_completion", "completion_disputed"): ({CUSTOMER}, "completed", False),
}
ACTIONS = sorted({action for action, _ in TRANSITIONS})


def party_of(user, service_request):
    """Return which side of the request the user is on, or None."""
    if user.id == service_request.customer_id:
        return CUSTOMER
    if user.id == service_request.specialist_user_id:
        return SPECIALIST
    return None


@transaction.atomic
def create_request(customer, **fields):
    service_request = ServiceRequest.objects.create(customer=customer, **fields)
    RequestStatusEvent.objects.create(
        request=service_request, actor=customer, from_status=None, to_status="new"
    )
    return service_request


@transaction.atomic
def change_status(request_id, user, action, reason=""):
    # The row lock makes a second change wait here until the first one is saved.
    # It then reads the new status, so two changes can never start from the same one.
    service_request = ServiceRequest.objects.select_for_update().get(id=request_id)

    party = party_of(user, service_request)
    if not any(party in rule[0] for key, rule in TRANSITIONS.items() if key[0] == action):
        raise PermissionDenied()
    rule = TRANSITIONS.get((action, service_request.status))
    if rule is None:
        raise InvalidTransition()
    allowed, next_status, reason_required = rule
    if party not in allowed:
        raise PermissionDenied()
    if reason_required and not reason.strip():
        raise ValidationError({"reason": ["Give a reason."]})

    RequestStatusEvent.objects.create(
        request=service_request,
        actor=user,
        from_status=service_request.status,
        to_status=next_status,
        reason=reason.strip(),
    )
    service_request.status = next_status
    if next_status == "completed":
        service_request.confirmed_at = timezone.now()
    service_request.save(update_fields=["status", "confirmed_at", "updated_at"])
    return service_request
