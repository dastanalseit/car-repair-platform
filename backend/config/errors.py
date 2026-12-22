"""Business-rule errors. DRF turns them into JSON with the given status."""
from rest_framework.exceptions import APIException


class Conflict(APIException):
    status_code = 409
    default_code = "conflict"


class InvalidTransition(Conflict):
    default_detail = "This action is not allowed in the current status."
    default_code = "invalid_transition"


class RequestNotCompleted(Conflict):
    default_detail = "A review is allowed only after the customer confirms completion."
    default_code = "request_not_completed"


class ReviewAlreadyExists(Conflict):
    default_detail = "This request already has a review."
    default_code = "review_already_exists"
