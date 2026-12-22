from django.contrib import admin
from django.urls import path

from accounts import views as accounts
from directory import views as directory
from reviews import views as reviews
from service_requests import views as requests

api = "api/v1/"
urlpatterns = [
    path("admin/", admin.site.urls),
    path(api + "auth/csrf/", accounts.CsrfView.as_view()),
    path(api + "auth/register/", accounts.RegisterView.as_view()),
    path(api + "auth/login/", accounts.LoginView.as_view()),
    path(api + "auth/logout/", accounts.LogoutView.as_view()),
    path(api + "auth/me/", accounts.MeView.as_view()),
    path(api + "specialists/", directory.SpecialistListView.as_view()),
    path(api + "specialists/<int:pk>/", directory.SpecialistDetailView.as_view()),
    path(api + "specialists/<int:pk>/reviews/", reviews.PublicReviewListView.as_view()),
    path(api + "requests/", requests.RequestListCreateView.as_view()),
    path(api + "requests/<int:pk>/", requests.RequestDetailView.as_view()),
    path(api + "requests/<int:pk>/history/", requests.RequestHistoryView.as_view()),
    path(api + "requests/<int:pk>/actions/", requests.RequestActionView.as_view()),
    path(api + "requests/<int:pk>/review/", reviews.RequestReviewView.as_view()),
]
