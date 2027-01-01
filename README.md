# GutGuard Mobile

[![CI](https://github.com/DhaRaNeeZH/GutGuard-Mobile/actions/workflows/ci.yml/badge.svg)](https://github.com/DhaRaNeeZH/GutGuard-Mobile/actions/workflows/ci.yml)

**"A Smart Mobile Application for Ulcer Awareness Through Habit Monitoring Among College Students"**

GutGuard Mobile is a Flutter Android application backed by a Python Flask REST API. It helps college students record meals, water intake, stress levels and digestive symptoms, receive daily on-device meal reminders, and review transparent, non-causal weekly habit summaries.

> **Important Medical Disclaimer:** GutGuard is a supportive habit-awareness and routine-monitoring tool. It is **not** a medical device, diagnostic system, or treatment tool. It does not diagnose peptic ulcers or gastritis, predict disease risk, calculate calories or nutrient amounts, or prescribe medication. All observations reflect self-reported entries using non-causal wording. Missing meal logs are described as *not logged*, not *skipped*. If you experience persistent, severe, or worsening symptoms, consult a qualified healthcare professional.

---

## Features

- **Authentication & Security:** Registration, login, profile, and server-side logout invalidation (`token_version` inside JWT claims), salted password hashing (Werkzeug), ownership isolation on every personal record, and token storage via Android Keystore (`flutter_secure_storage`).
- **Indian Food Catalogue & Meal Logging:** Category-first search across 9 categories, 120 curated Indian dishes, and 280+ regional aliases (including Tamil and Hindi transliterations), typo-tolerant fuzzy fallback (e.g., `iddli` → *Idli*), local **Recent Foods** quick-pick chips (last 5 items), custom food submission, and immutable `food_name_snapshot` history preservation.
- **Water, Stress & Symptom Journals:** Quick-add hydration logging (with illustrative 1500 ml / 2500 ml reference values), 1–5 stress entries with optional meal linking and notes, and symptom logging with severity and owner-only edit/delete.
- **Rule-Based Insights Engine:** Explainable daily observations (`GG-001` to `GG-006`) and 7-day same-day factor co-occurrence summaries (`WK-001` to `WK-005`), plus a gentle consultation reminder when symptoms are logged on 3 or more of 7 days.
- **Nutrient Variety (Approximate & Descriptive):** Conservative food-group tags (`protein`, `calcium`, `iron`, `fibre`, `vitamin_c`; max 3 per food) shown as calm chips in Food Search and Log Meal, plus a *Nutrient Variety This Week* summary card showing days logged (`often`, `sometimes`, `rarely`, or `not_enough_data`). No grams, calories, RDA targets, or deficiency claims. See [docs/nutrient_tag_review.md](docs/nutrient_tag_review.md).
- **On-Device Android Meal Reminders:** Daily local notifications via `flutter_local_notifications` with master and per-meal toggles (breakfast, lunch, evening snack, dinner), inexact battery-friendly scheduling, notification tap routing to `LogMealScreen` with `meal_type` preselected, and reboot receivers.
- **Urgent Medical Care Info Card:** Static, collapsible `UrgentCareCard` displayed on Symptoms and Insights screens independently of logged data.

---

## Architecture

- **Mobile Client:** Flutter + Dart (Material 3, `provider` state management, `http`, `flutter_secure_storage`, `flutter_local_notifications`, `fl_chart`, `intl`, `shared_preferences`)
- **Backend API:** Python (`>=3.10`) + Flask 3.x REST API (10 blueprint route groups, JSON error handlers, JWT auth via `Flask-JWT-Extended`, CORS)
- **ORM & Migrations:** SQLAlchemy + Alembic (`Flask-Migrate`) — 13 relational tables with CHECK constraints and `ON DELETE SET NULL` snapshot preservation
- **Database:** MySQL 8.4 (`utf8mb4`, validated locally via isolated `gutguard_test` database) and SQLite fallback for lightweight local development
- **Analysis:** Deterministic, rule-based Python logic (no machine learning)

---

## Project Structure

```text
GutGuard-Mobile/
├── backend/
│   ├── app/
│   │   ├── __init__.py          # Flask application factory & blueprint registration
│   │   ├── config.py            # Environment config (backend/.env -> root .env)
│   │   ├── extensions.py        # SQLAlchemy, JWT, Migrate, CORS instances
│   │   ├── models.py            # 13 relational SQLAlchemy models & constraints
│   │   ├── routes/              # auth, catalogue, dashboard, insights, meals, reminders, stress, symptoms, water
│   │   └── seeds/               # catalogue_seeder.py (+ dev-only demo/sample week seeders)
│   ├── migrations/              # Alembic config & 3 versioned migrations
│   ├── tests/                   # 9 pytest test modules
│   ├── requirements.txt
│   └── run.py
├── docs/
│   └── nutrient_tag_review.md   # Catalogue nutrient tag review table
├── mobile/
│   └── gutguard_app/
│       ├── android/             # Android Gradle & manifest config
│       ├── assets/              # App image assets
│       ├── lib/                 # core/, models/, providers/, screens/, services/, widgets/
│       ├── test/                # Flutter unit & widget tests
│       ├── pubspec.yaml
│       └── README.md            # Mobile quick-start guide
├── .env.example                 # Safe environment variable template
├── .gitignore
├── pytest.ini
├── README.md
└── run.py                       # Root launcher for Flask backend (0.0.0.0:5000)
```

---

## Prerequisites

- **Python** 3.10 or later
- **Flutter SDK** 3.10.0 or later (with Dart `>=3.0.0 <4.0.0`)
- **Android Studio / Android SDK** and an Android Emulator (or physical Android device)
- **MySQL 8.4** *(optional if using SQLite for local development)*

---

## Setup & Running Locally (Windows PowerShell)

### 1. Backend Environment Setup

```powershell
cd D:\Projects\GutGuard-Mobile

# Create and activate virtual environment
python -m venv backend\.venv
.\backend\.venv\Scripts\Activate.ps1

# Install Python dependencies
pip install -r backend\requirements.txt
```

### 2. Environment Configuration

Copy `.env.example` to `.env` (or `backend\.env`) and update your values. **Never commit `.env`.**

> **Load precedence:** `backend/app/config.py` checks `backend/.env` first, then falls back to the project root `.env`.

Generate strong random secrets (32+ bytes for HS256 JWT compatibility):
```powershell
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

```powershell
Copy-Item .env.example .env
```

#### Option A: SQLite (Quickest Local Dev — No MySQL Required)
```ini
USE_SQLITE=true
SECRET_KEY=<paste-generated-32+-byte-secret>
JWT_SECRET_KEY=<paste-generated-32+-byte-jwt-secret>
```

#### Option B: MySQL 8.4 (`utf8mb4`)
Create the database:
```sql
CREATE DATABASE IF NOT EXISTS gutguard
CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;
```
Set credentials in `.env`:
```ini
DB_HOST=127.0.0.1
DB_PORT=3306
DB_NAME=gutguard
DB_USER=root
DB_PASSWORD=your_local_mysql_password
USE_SQLITE=false
```

### 3. Database Migrations & Food Catalogue Seeding

Run Alembic migrations from `backend/`:
```powershell
cd D:\Projects\GutGuard-Mobile\backend
$env:FLASK_APP = "run.py"
.\.venv\Scripts\flask.exe db upgrade
```

Seed the 9 categories, 120 Indian dishes, and 280+ aliases (idempotent) from the project root:
```powershell
cd D:\Projects\GutGuard-Mobile
.\backend\.venv\Scripts\python.exe -m backend.app.seeds.catalogue_seeder
```

### 4. Start the Backend API

```powershell
cd D:\Projects\GutGuard-Mobile
.\backend\.venv\Scripts\python.exe run.py
```

Verify in your browser:
```text
http://127.0.0.1:5000/api/health
```

### 5. Run the Flutter Mobile App

```powershell
cd D:\Projects\GutGuard-Mobile\mobile\gutguard_app
flutter pub get
flutter run
```

#### Emulator & Physical Device Networking
Configured in `mobile/gutguard_app/lib/core/constants.dart`:
- **Android Emulator:** `useEmulator = true` connects to `http://10.0.2.2:5000/api`.
- **Physical Phone:** Set `useEmulator = false` and update `pcLanIp` to your PC's local Wi-Fi IPv4 address.
- **Note:** `android:usesCleartextTraffic="true"` in `AndroidManifest.xml` is strictly for local HTTP development. Production builds must use HTTPS and set it to `false`.

---

## Running Tests & Static Analysis

### Backend (`pytest`)
Run from `backend/` so Alembic resolves `migrations/` relative to the working directory.

**1. SQLite Unit, API & E2E Tests (no MySQL required):**
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest tests --ignore=tests/test_mysql_validation.py -v
```

**2. Full Suite Including MySQL 8.4 Integration Tests (requires running MySQL + configured `DB_*` credentials in `.env`):**
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest tests -v
```
- `backend/tests/test_mysql_validation.py` runs against an isolated `gutguard_test` database and verifies all 13 tables, CHECK constraints, snapshot preservation, cascade isolation, and Alembic migration downgrade/re-upgrade.

### Flutter Tests & Analyze
```powershell
cd D:\Projects\GutGuard-Mobile\mobile\gutguard_app
flutter test --no-pub
flutter analyze --no-pub
```

---

## Development Seeders

Optional manual scripts in `backend/app/seeds/` (never executed at app startup):
- `catalogue_seeder.py` — reference categories, 120 foods, aliases, and conservative `nutrient_tags`.
- `demo_week_seeder.py` — creates/resets a synthetic demo account (`demo@gutguard.test`) with 7 days of sample entries.
- `sample_week_seeder.py` — creates/resets a synthetic sample account (`priya.cs26@college.edu`) with 7 days of sample entries.

> **Security Note:** Do not deploy the dev seeders, default fallback secret keys in `config.py`, debug release signing config (`signingConfigs.debug` in `android/app/build.gradle`), or `usesCleartextTraffic="true"` to production.

---

## Related Repository

- Older web prototype: `https://github.com/DhaRaNeeZH/GutGuard` (kept separate from this mobile repository).
