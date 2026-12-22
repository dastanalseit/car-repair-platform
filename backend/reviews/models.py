from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q

from service_requests.models import ServiceRequest


class Review(models.Model):
    # OneToOneField creates a UNIQUE constraint on request_id (BR-01).
    # The author is request.customer, so there is no author field to forge.
    request = models.OneToOneField(ServiceRequest, on_delete=models.PROTECT)
    score = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    comment = models.TextField()
    visibility = models.CharField(
        max_length=10, choices=[("published", "published"), ("hidden", "hidden")],
        default="published",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(score__gte=1, score__lte=5), name="score_between_1_and_5"
            )
        ]
