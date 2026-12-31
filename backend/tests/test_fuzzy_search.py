"""Tests for typo-tolerant fuzzy fallback in GET /api/catalogue/search."""
import pytest

from backend.app import create_app
from backend.app.extensions import db
from backend.app.models import FoodAlias, FoodCatalogue, FoodCategory


@pytest.fixture
def search_client():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        cat = FoodCategory(name="South Indian Breakfast", sort_order=1)
        db.session.add(cat)
        db.session.flush()

        idli = FoodCatalogue(
            name="Idli",
            name_normalized="idli",
            category_id=cat.id,
            status="active",
        )
        dosa = FoodCatalogue(
            name="Dosa",
            name_normalized="dosa",
            category_id=cat.id,
            status="active",
        )
        biryani = FoodCatalogue(
            name="Chicken Biryani",
            name_normalized="chicken biryani",
            category_id=cat.id,
            status="active",
        )
        db.session.add_all([idli, dosa, biryani])
        db.session.flush()

        db.session.add(
            FoodAlias(food_id=dosa.id, alias="Dosai", alias_normalized="dosai")
        )
        db.session.commit()

        yield app.test_client()
        db.session.remove()
        db.drop_all()


def test_fuzzy_matches_common_typos(search_client):
    resp = search_client.get("/api/catalogue/search?q=iddli")
    assert resp.status_code == 200
    names = [item["name"] for item in resp.get_json()["results"]]
    assert "Idli" in names

    resp_biryani = search_client.get("/api/catalogue/search?q=biriyani")
    assert resp_biryani.status_code == 200
    biryani_names = [item["name"] for item in resp_biryani.get_json()["results"]]
    assert "Chicken Biryani" in biryani_names


def test_fuzzy_matches_alias_typo(search_client):
    resp = search_client.get("/api/catalogue/search?q=dhosa")
    assert resp.status_code == 200
    names = [item["name"] for item in resp.get_json()["results"]]
    assert "Dosa" in names


def test_fuzzy_ignores_unrelated_query(search_client):
    resp = search_client.get("/api/catalogue/search?q=zzzzquantum")
    assert resp.status_code == 200
    assert resp.get_json()["results"] == []


def test_fuzzy_skips_short_queries(search_client):
    resp = search_client.get("/api/catalogue/search?q=xz")
    assert resp.status_code == 200
    assert resp.get_json()["results"] == []
