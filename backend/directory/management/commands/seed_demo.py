"""Creates fictional demo data. Running it again changes nothing."""
from django.core.management.base import BaseCommand

from accounts.models import User
from directory.models import City, ServiceCategory, SpecialistProfile, SpecialistService

PASSWORD = "demo-pass-2026"


class Command(BaseCommand):
    help = "Create fictional specialists and one customer"

    def handle(self, *args, **options):
        city, _ = City.objects.get_or_create(name="Almaty")
        category, _ = ServiceCategory.objects.get_or_create(name="Auto electrical repair")
        people = [
            ("customer@example.com", "Demo Customer", "customer"),
            ("master1@example.com", "Demo Garage One", "specialist"),
            ("master2@example.com", "Demo Garage Two", "specialist"),
        ]
        for email, name, role in people:
            user = User.objects.filter(email=email).first()
            if user is None:
                user = User.objects.create_user(
                    email=email, password=PASSWORD, display_name=name, role=role
                )
            if role == "specialist":
                profile, _ = SpecialistProfile.objects.get_or_create(
                    user=user, defaults={"city": city, "public_name": name, "is_published": True}
                )
                SpecialistService.objects.get_or_create(specialist=profile, category=category)
        self.stdout.write("Demo data is ready. All names are fictional.")
