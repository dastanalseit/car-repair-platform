from django.shortcuts import get_object_or_404
from rest_framework import generics, serializers
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from directory.views import published_specialists
from service_requests.views import visible_requests

from .models import Review
from .rules import submit_review


class ReviewInput(serializers.Serializer):
    score = serializers.IntegerField(min_value=1, max_value=5)
    comment = serializers.CharField(min_length=10, max_length=2000)

    def validate(self, data):
        extra = set(self.initial_data) - {"score", "comment"}
        if extra:
            raise serializers.ValidationError(f"Unknown fields: {', '.join(sorted(extra))}")
        return data


class PublicReviewSerializer(serializers.ModelSerializer):
    customer_display_name = serializers.CharField(source="request.customer.display_name")
    verified_request = serializers.ReadOnlyField(default=True)

    class Meta:
        model = Review
        fields = [
            "id", "customer_display_name", "score", "comment", "created_at", "verified_request",
        ]


class RequestReviewView(APIView):
    def post(self, request, pk):
        service_request = get_object_or_404(visible_requests(request.user), pk=pk)
        form = ReviewInput(data=request.data)
        form.is_valid(raise_exception=True)
        review = submit_review(service_request, request.user, **form.validated_data)
        return Response(PublicReviewSerializer(review).data, status=201)


class PublicReviewListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = PublicReviewSerializer

    def get_queryset(self):
        specialist = get_object_or_404(published_specialists(), pk=self.kwargs["pk"])
        return Review.objects.filter(
            visibility="published", request__specialist_service__specialist=specialist
        ).select_related("request__customer").order_by("-created_at", "-id")
