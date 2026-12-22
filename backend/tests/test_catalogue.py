"""T-06, T-07 and T-16: search, rating order and rating calculation (F-02, F-08)."""
import pytest

from .conftest import add_reviews, client_for, make_service

pytestmark = pytest.mark.django_db
URL = "/api/v1/specialists/"


def test_t06_search_returns_only_published_matches():
    match = make_service()
    make_service(city="Astana")
    make_service(category="Engine repair")
    make_service(published=False)
    params = {"city_id": match.specialist.city_id, "service_category_id": match.category_id}
    assert [p["id"] for p in client_for().get(URL, params).data["results"]] == [match.specialist_id]
    assert client_for().get(URL, {"city_id": "abc"}).status_code == 400


def test_t07_rating_order():
    unrated, two, five, best = (make_service() for _ in range(4))
    add_reviews(two, [5, 4])
    add_reviews(five, [5, 5, 5, 5, 4, 4, 4, 4])
    add_reviews(best, [5])
    order = [p["id"] for p in client_for().get(URL).data["results"]]
    assert order == [s.specialist_id for s in (best, five, two, unrated)]


def test_t16_rating_before_and_after_hiding():
    service = make_service()
    reviews = add_reviews(service, [5, 4, 3])

    def shown():
        data = client_for().get(f"{URL}{service.specialist_id}/").data
        return data["rating"], data["review_count"]

    assert shown() == ("4.0", 3)
    reviews[2].visibility = "hidden"
    reviews[2].save()
    assert shown() == ("4.5", 2)
    for review in reviews[:2]:
        review.visibility = "hidden"
        review.save()
    assert shown() == (None, 0)
