"""The verified-review rule."""
from django.db import IntegrityError, transaction
from rest_framework.exceptions import PermissionDenied

from config.errors import RequestNotCompleted, ReviewAlreadyExists

from .models import Review


def submit_review(service_request, user, score, comment):
    if user.id != service_request.customer_id:
        raise PermissionDenied()
    # Completed is a final status, so it cannot change between this check and the insert.
    if service_request.status != "completed":
        raise RequestNotCompleted()
    try:
        # The UNIQUE constraint decides which of two simultaneous reviews is saved.
        with transaction.atomic():
            return Review.objects.create(request=service_request, score=score, comment=comment)
    except IntegrityError as error:
        if getattr(error.__cause__, "sqlstate", "") == "23505":  # unique_violation
            raise ReviewAlreadyExists() from error
        raise
