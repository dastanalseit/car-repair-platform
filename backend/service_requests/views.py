from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import generics, serializers
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from directory.models import SpecialistService

from . import workflow
from .models import RequestStatusEvent, ServiceRequest


def visible_requests(user):
    """Only the user's own requests. Anything else looks as if it does not exist (404)."""
    return ServiceRequest.objects.filter(
        Q(customer=user) | Q(specialist_service__specialist__user=user)
    ).select_related("specialist_service__specialist", "specialist_service__category")


class RequestSerializer(serializers.ModelSerializer):
    specialist_service_id = serializers.PrimaryKeyRelatedField(
        source="specialist_service",
        queryset=SpecialistService.objects.filter(is_active=True, specialist__is_published=True),
    )
    specialist_name = serializers.CharField(
        source="specialist_service.specialist.public_name", read_only=True
    )
    problem_description = serializers.CharField(min_length=10, max_length=2000)
    contact_phone = serializers.RegexField(r"^\+?[0-9]{10,15}$")

    class Meta:
        model = ServiceRequest
        fields = [
            "id", "specialist_service_id", "specialist_name", "vehicle_make", "vehicle_model",
            "vehicle_year", "problem_description", "contact_phone", "status", "created_at",
            "confirmed_at",
        ]
        read_only_fields = ["status", "created_at", "confirmed_at"]


class EventSerializer(serializers.ModelSerializer):
    actor = serializers.CharField(source="actor.display_name")

    class Meta:
        model = RequestStatusEvent
        fields = ["id", "from_status", "to_status", "actor", "reason", "created_at"]


class ActionSerializer(serializers.Serializer):
    action = serializers.ChoiceField(choices=workflow.ACTIONS)
    reason = serializers.CharField(required=False, allow_blank=True, max_length=1000, default="")


class RequestListCreateView(generics.ListCreateAPIView):
    serializer_class = RequestSerializer

    def get_queryset(self):
        return visible_requests(self.request.user).order_by("-created_at", "-id")

    def perform_create(self, serializer):
        if self.request.user.role != "customer":
            raise PermissionDenied()
        serializer.instance = workflow.create_request(
            self.request.user, **serializer.validated_data
        )


class RequestDetailView(generics.RetrieveAPIView):
    serializer_class = RequestSerializer

    def get_queryset(self):
        return visible_requests(self.request.user)


class RequestHistoryView(APIView):
    def get(self, request, pk):
        service_request = get_object_or_404(visible_requests(request.user), pk=pk)
        events = service_request.events.select_related("actor")
        return Response(EventSerializer(events, many=True).data)


class RequestActionView(APIView):
    def post(self, request, pk):
        get_object_or_404(visible_requests(request.user), pk=pk)
        form = ActionSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        changed = workflow.change_status(pk, request.user, **form.validated_data)
        return Response(RequestSerializer(changed).data)
