from django.conf import settings
from django.db import models


class City(models.Model):
    name = models.CharField(max_length=80, unique=True)


class ServiceCategory(models.Model):
    name = models.CharField(max_length=80, unique=True)


class SpecialistProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    city = models.ForeignKey(City, on_delete=models.PROTECT)
    public_name = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    is_published = models.BooleanField(default=False)


class SpecialistService(models.Model):
    specialist = models.ForeignKey(
        SpecialistProfile, on_delete=models.PROTECT, related_name="services"
    )
    category = models.ForeignKey(ServiceCategory, on_delete=models.PROTECT)
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["specialist", "category"], name="one_offering_per_category"
            )
        ]
