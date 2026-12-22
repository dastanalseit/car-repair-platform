from django.contrib.auth.models import AbstractUser, UserManager
from django.db import models


class AccountManager(UserManager):
    def create_user(self, email, password=None, **extra):
        email = email.strip().lower()
        return super().create_user(username=email, email=email, password=password, **extra)

    def create_superuser(self, email, password=None, **extra):
        email = email.strip().lower()
        extra["role"] = User.Role.ADMINISTRATOR
        return super().create_superuser(username=email, email=email, password=password, **extra)


class User(AbstractUser):
    class Role(models.TextChoices):
        CUSTOMER = "customer"
        SPECIALIST = "specialist"
        ADMINISTRATOR = "administrator"

    # Emails are stored in lower case, so unique=True also blocks A@x.kz and a@x.kz.
    email = models.EmailField(unique=True)
    display_name = models.CharField(max_length=80)
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.CUSTOMER)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["display_name"]
    objects = AccountManager()
