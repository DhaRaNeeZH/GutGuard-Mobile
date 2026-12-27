"""
End-to-End Student Journey Integration Test for GutGuard Mobile (Milestone 25%).

Simulates the complete user flow exercised by the mobile Flutter app:
1. Registration & Login (JWT token acquisition)
2. Fresh Dashboard Inspection (Empty state)
3. Indian Food Catalogue & Transliteration/Alias Search
4. Custom Food Submission
5. Log Breakfast with Catalogue Items & Context Tags
6. Log Lunch with Catalogue & Custom Food Items
7. Verify Live Dashboard Metrics & Today's Status
8. Verify Meal Journal History & Snapshot Integrity
9. Delete Meal Record & Verify Dashboard Synch
10. Logout & Server-Side Token Invalidation (token_version enforcement)
"""

import pytest
from backend.app import create_app
from backend.app.extensions import db
from backend.app.models import Role, User, FoodCatalogue, FoodAlias, FoodCategory
from backend.app.seeds.catalogue_seeder import seed_catalogue, seed_roles


@pytest.fixture
def e2e_client():
    app = create_app("testing")
    app.config.update({
        'TESTING': True,
        'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:',
        'JWT_SECRET_KEY': 'e2e-test-secret-key-gutguard-mobile-2026',
    })

    with app.app_context():
        db.create_all()

        seed_roles()
        seed_catalogue()

        with app.test_client() as client:
            yield client

        db.session.remove()
        db.drop_all()


def test_complete_student_end_to_end_journey(e2e_client):
    """Executes the full end-to-end student flow across the mobile REST API."""

    # ──────────────────────────────────────────────────────────────────────────
    # 1. Registration
    # ──────────────────────────────────────────────────────────────────────────
    reg_payload = {
        'email': 'priya.sharma@university.edu',
        'password': 'StudentSecret123!',
        'display_name': 'Priya Sharma',
        'student_id': 'MCA-2026-088',
    }
    reg_res = e2e_client.post('/api/auth/register', json=reg_payload)
    assert reg_res.status_code == 201
    reg_data = reg_res.get_json()
    assert reg_data['status'] == 'success'
    assert reg_data['user']['display_name'] == 'Priya Sharma'
    assert 'tokens' in reg_data
    access_token = reg_data['tokens']['access_token']
    auth_headers = {'Authorization': f'Bearer {access_token}'}

    # ──────────────────────────────────────────────────────────────────────────
    # 2. Fresh Dashboard (Empty state)
    # ──────────────────────────────────────────────────────────────────────────
    dash_res = e2e_client.get('/api/dashboard/summary?date=2026-11-05', headers=auth_headers)
    assert dash_res.status_code == 200
    dash_data = dash_res.get_json()
    assert dash_data['total_meals_logged'] == 0
    assert dash_data['today_meals']['breakfast']['logged'] is False
    assert dash_data['today_meals']['lunch']['logged'] is False
    assert dash_data['today_meals']['dinner']['logged'] is False
    assert len(dash_data['recent_meals']) == 0

    # ──────────────────────────────────────────────────────────────────────────
    # 3. Indian Food Catalogue & Alias Search
    # ──────────────────────────────────────────────────────────────────────────
    # Test English name search
    cat_res1 = e2e_client.get('/api/catalogue/search?q=dosa', headers=auth_headers)
    assert cat_res1.status_code == 200
    results1 = cat_res1.get_json()['results']
    assert len(results1) >= 1
    dosa_food = next(f for f in results1 if 'Masala Dosa' in f['name'] or 'Plain Dosa' in f['name'])
    assert dosa_food['serving_unit'] == 'piece'

    # Test Tamil transliteration alias search: "thayir sadam" -> Curd Rice
    cat_res2 = e2e_client.get('/api/catalogue/search?q=thayir+sadam', headers=auth_headers)
    assert cat_res2.status_code == 200
    results2 = cat_res2.get_json()['results']
    assert len(results2) >= 1
    curd_rice_food = next(f for f in results2 if f['name'] == 'Curd Rice')
    assert 'thayir sadam' in [a.lower() for a in curd_rice_food['aliases']]

    # Test Beverage search: "coffee"
    cat_res3 = e2e_client.get('/api/catalogue/search?q=coffee', headers=auth_headers)
    assert cat_res3.status_code == 200
    coffee_food = cat_res3.get_json()['results'][0]
    assert 'Coffee' in coffee_food['name']

    # ──────────────────────────────────────────────────────────────────────────
    # 4. Custom Food Submission
    # ──────────────────────────────────────────────────────────────────────────
    custom_payload = {
        'name': 'Grandmother Pepper Rasam',
        'category_name': 'Soups & Rasams',
        'serving_unit': 'cup',
        'spice_level': 2,
    }
    cust_res = e2e_client.post('/api/catalogue/custom-food', json=custom_payload, headers=auth_headers)
    assert cust_res.status_code == 201
    custom_food = cust_res.get_json()['custom_food']
    assert custom_food['is_custom'] is True
    assert custom_food['name'] == 'Grandmother Pepper Rasam'
    custom_food_id = custom_food['id']

    # ──────────────────────────────────────────────────────────────────────────
    # 5. Log Meal 1 — Breakfast
    # ──────────────────────────────────────────────────────────────────────────
    meal1_payload = {
        'meal_type': 'breakfast',
        'meal_time': '2026-11-05T08:30:00',
        'hunger_before': 4,
        'fullness_after': 4,
        'notes': 'Breakfast before 9am algorithm lecture',
        'items': [
            {
                'food_id': dosa_food['id'],
                'food_name_snapshot': dosa_food['name'],
                'quantity': 2.0,
                'unit': 'piece',
            },
            {
                'food_id': coffee_food['id'],
                'food_name_snapshot': coffee_food['name'],
                'quantity': 1.0,
                'unit': 'cup',
            },
        ],
        'context_tags': ['Ate while studying', 'Caffeine with meal'],
    }
    m1_res = e2e_client.post('/api/meals', json=meal1_payload, headers=auth_headers)
    assert m1_res.status_code == 201
    m1_data = m1_res.get_json()['meal']
    m1_id = m1_data['id']
    assert len(m1_data['items']) == 2
    assert set(m1_data['context_tags']) == {'Ate while studying', 'Caffeine with meal'}

    # ──────────────────────────────────────────────────────────────────────────
    # 6. Log Meal 2 — Lunch (with Custom Food)
    # ──────────────────────────────────────────────────────────────────────────
    meal2_payload = {
        'meal_type': 'lunch',
        'meal_time': '2026-11-05T13:15:00',
        'hunger_before': 3,
        'fullness_after': 3,
        'notes': 'Dining hall lunch with friends',
        'items': [
            {
                'food_id': curd_rice_food['id'],
                'food_name_snapshot': curd_rice_food['name'],
                'quantity': 1.0,
                'unit': 'plate',
            },
            {
                'custom_food_id': custom_food_id,
                'food_name_snapshot': custom_food['name'],
                'quantity': 1.0,
                'unit': 'cup',
            },
        ],
        'context_tags': ['Dining hall / Mess', 'Rushed eating'],
    }
    m2_res = e2e_client.post('/api/meals', json=meal2_payload, headers=auth_headers)
    assert m2_res.status_code == 201
    m2_data = m2_res.get_json()['meal']
    m2_id = m2_data['id']
    assert len(m2_data['items']) == 2

    # ──────────────────────────────────────────────────────────────────────────
    # 7. Verify Live Dashboard Metrics
    # ──────────────────────────────────────────────────────────────────────────
    dash_res2 = e2e_client.get('/api/dashboard/summary?date=2026-11-05', headers=auth_headers)
    assert dash_res2.status_code == 200
    dash_data2 = dash_res2.get_json()
    assert dash_data2['total_meals_logged'] == 2
    assert dash_data2['today_meals']['breakfast']['logged'] is True
    assert dash_data2['today_meals']['breakfast']['count'] == 1
    assert dash_data2['today_meals']['lunch']['logged'] is True
    assert dash_data2['today_meals']['lunch']['count'] == 1
    assert dash_data2['today_meals']['dinner']['logged'] is False
    assert len(dash_data2['recent_meals']) == 2
    # Verify latest meal is first
    assert dash_data2['recent_meals'][0]['id'] == m2_id
    assert dash_data2['recent_meals'][1]['id'] == m1_id

    # ──────────────────────────────────────────────────────────────────────────
    # 8. Verify Meal Journal History & Snapshot Integrity
    # ──────────────────────────────────────────────────────────────────────────
    journal_res = e2e_client.get('/api/meals', headers=auth_headers)
    assert journal_res.status_code == 200
    journal = journal_res.get_json()['meals']
    assert len(journal) == 2

    # Verify date filtering
    journal_date_res = e2e_client.get('/api/meals?date=2026-11-05', headers=auth_headers)
    assert journal_date_res.status_code == 200
    assert len(journal_date_res.get_json()['meals']) == 2

    empty_date_res = e2e_client.get('/api/meals?date=2026-10-01', headers=auth_headers)
    assert empty_date_res.status_code == 200
    assert len(empty_date_res.get_json()['meals']) == 0

    # ──────────────────────────────────────────────────────────────────────────
    # 9. Delete Meal 1 and Verify Immediate Dashboard Sync
    # ──────────────────────────────────────────────────────────────────────────
    del_res = e2e_client.delete(f'/api/meals/{m1_id}', headers=auth_headers)
    assert del_res.status_code == 200

    dash_res3 = e2e_client.get('/api/dashboard/summary?date=2026-11-05', headers=auth_headers)
    assert dash_res3.status_code == 200
    dash_data3 = dash_res3.get_json()
    assert dash_data3['total_meals_logged'] == 1
    assert dash_data3['today_meals']['breakfast']['logged'] is False
    assert dash_data3['today_meals']['lunch']['logged'] is True
    assert len(dash_data3['recent_meals']) == 1

    # ──────────────────────────────────────────────────────────────────────────
    # 10. Logout & Server-Side Token Invalidation (token_version)
    # ──────────────────────────────────────────────────────────────────────────
    logout_res = e2e_client.post('/api/auth/logout', headers=auth_headers)
    assert logout_res.status_code == 200

    # Ensure token cannot be reused
    blocked_res = e2e_client.get('/api/dashboard/summary', headers=auth_headers)
    assert blocked_res.status_code == 401
    assert 'revoked' in blocked_res.get_json()['msg'].lower()
