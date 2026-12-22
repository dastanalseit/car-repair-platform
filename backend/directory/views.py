from django.db.models import Avg, Count, F, Q
from rest_framework import generics, serializers
from rest_framework.permissions import AllowAny

from .models import SpecialistProfile


def published_specialists():
    """Published profiles with the rating worked out from published reviews only."""
    shown = Q(services__servicerequest__review__visibility="published")
    review = "services__servicerequest__review"
    return (
        SpecialistProfile.objects.filter(is_published=True, user__is_active=True)
        .select_related("city")
        .prefetch_related("services__category")
        .annotate(
            mean=Avg(review + "__score", filter=shown),
            review_count=Count(review, filter=shown),
        )
        .order_by(F("mean").desc(nulls_last=True), "-review_count", "id")
    )


class SpecialistSerializer(serializers.ModelSerializer):
    city = serializers.CharField(source="city.name")
    services = serializers.SerializerMethodField()
    rating = serializers.SerializerMethodField()
    review_count = serializers.IntegerField()

    class Meta:
        model = SpecialistProfile
        fields = ["id", "public_name", "city", "description", "services", "rating", "review_count"]

    def get_services(self, profile):
        return [
            {"id": s.id, "category": s.category.name} for s in profile.services.all() if s.is_active
        ]

    def get_rating(self, profile):
        # None means "Not yet rated".
        return None if profile.mean is None else f"{profile.mean:.1f}"


class SearchParams(serializers.Serializer):
    city_id = serializers.IntegerField(required=False)
    service_category_id = serializers.IntegerField(required=False)


class SpecialistListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = SpecialistSerializer

    def get_queryset(self):
        params = SearchParams(data=self.request.query_params)
        params.is_valid(raise_exception=True)
        found = published_specialists()
        if "city_id" in params.validated_data:
            found = found.filter(city_id=params.validated_data["city_id"])
        if "service_category_id" in params.validated_data:
            # A subquery keeps this filter away from the rating joins.
            offering = SpecialistProfile.objects.filter(
                services__category_id=params.validated_data["service_category_id"],
                services__is_active=True,
            )
            found = found.filter(id__in=offering.values("id"))
        return found


class SpecialistDetailView(generics.RetrieveAPIView):
    permission_classes = [AllowAny]
    serializer_class = SpecialistSerializer

    def get_queryset(self):
        return published_specialists()
