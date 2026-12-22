from django.conf import settings
from django.db import models
from django.db.models import Q

from directory.models import SpecialistService


class ServiceRequest(models.Model):
    class Status(models.TextChoices):
        NEW = "new"
        ACCEPTED = "accepted"
        DECLINED = "declined"
        CANCELLED = "cancelled"
        IN_PROGRESS = "in_progress"
        AWAITING_CONFIRMATION = "awaiting_confirmation"
        COMPLETION_DISPUTED = "completion_disputed"
        COMPLETED = "completed"

    customer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    specialist_service = models.ForeignKey(SpecialistService, on_delete=models.PROTECT)
    vehicle_make = models.CharField(max_length=60)
    vehicle_model = models.CharField(max_length=60)
    vehicle_year = models.PositiveSmallIntegerField(null=True, blank=True)
    problem_description = models.TextField()
    contact_phone = models.CharField(max_length=20)
    status = models.CharField(max_length=30, choices=Status.choices, default=Status.NEW)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    confirmed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            # "Completed" and the customer's confirmation always go together.
            models.CheckConstraint(
                condition=Q(status="completed", confirmed_at__isnull=False)
                | (~Q(status="completed") & Q(confirmed_at__isnull=True)),
                name="completed_needs_confirmation",
            )
        ]

    @property
    def specialist_user_id(self):
        return self.specialist_service.specialist.user_id


class RequestStatusEvent(models.Model):
    request = models.ForeignKey(ServiceRequest, on_delete=models.PROTECT, related_name="events")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    from_status = models.CharField(max_length=30, null=True)
    to_status = models.CharField(max_length=30)
    reason = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]
