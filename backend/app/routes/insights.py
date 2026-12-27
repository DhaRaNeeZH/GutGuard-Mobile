"""GutGuard Mobile — Weekly Insights Blueprint.

Read-only 7-day habit summary across meals, water, stress, and symptoms.
Strictly descriptive and non-diagnostic: reports co-occurring observations
("also logged") without causal or clinical claims.

Endpoint:
- GET /api/insights/weekly : Returns 7-day habit aggregations and observations.
"""
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Set, Tuple

from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity, jwt_required

from ..extensions import db
from ..models import Meal, StressEntry, SymptomLog, User, WaterLog, utc_now

insights_bp = Blueprint("insights", __name__, url_prefix="/api/insights")

# ── Thresholds & Reference Constants ──────────────────────────────────────────
WINDOW_DAYS = 7
LATE_MEAL_HOUR = 21  # 21:00 (9:00 PM) or later in local time
WATER_REFERENCE_ML = 2500.0
LOW_WATER_THRESHOLD_ML = 1500.0
HIGH_STRESS_LEVEL = 4
DOCTOR_NUDGE_SYMPTOM_DAYS = 3
MEAL_TYPES = ("breakfast", "lunch", "dinner", "snack")

# Nutrient variety thresholds & display labels (approximate, non-diagnostic)
NUTRIENT_KEYS = ("protein", "calcium", "iron", "fibre", "vitamin_c")
NUTRIENT_DISPLAY_NAMES = {
    "protein": "Protein",
    "calcium": "Calcium",
    "iron": "Iron",
    "fibre": "Fibre",
    "vitamin_c": "Vitamin C",
}
NUTRIENT_MIN_DAYS_WITH_MEALS = 3
NUTRIENT_OFTEN_DAYS = 5
NUTRIENT_SOMETIMES_DAYS = 2
NUTRIENT_TOP_FOODS_LIMIT = 3

MEDICAL_DISCLAIMER = (
    "GutGuard is a supportive habit-monitoring and lifestyle-awareness tool. "
    "It is NOT a medical device and does NOT provide medical advice, diagnosis, "
    "or treatment. Consult a qualified healthcare professional for persistent symptoms."
)


def _to_local_dt(dt: datetime, tz_offset_min: int) -> datetime:
    """Convert a UTC (naive or aware) datetime to naive local datetime."""
    if dt.tzinfo is not None:
        dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt + timedelta(minutes=tz_offset_min)


def _median_time_str(minutes_list: List[int]) -> Optional[str]:
    """Return median local time as 'HH:MM' from minutes-since-midnight, or None."""
    if not minutes_list:
        return None
    ordered = sorted(minutes_list)
    n = len(ordered)
    if n % 2 == 1:
        median_min = ordered[n // 2]
    else:
        median_min = round((ordered[n // 2 - 1] + ordered[n // 2]) / 2)
    hours, mins = divmod(median_min, 60)
    return f"{hours:02d}:{mins:02d}"


def _resolve_window(date_str: Optional[str], tz_offset_min: int) -> Tuple[date, date, datetime, datetime]:
    """Compute local [start_date, end_date] and naive UTC [start_utc, end_utc) for 7 days."""
    if date_str:
        try:
            end_date = datetime.strptime(date_str, "%Y-%m-%d").date()
        except ValueError:
            end_date = _to_local_dt(utc_now(), tz_offset_min).date()
    else:
        end_date = _to_local_dt(utc_now(), tz_offset_min).date()

    start_date = end_date - timedelta(days=WINDOW_DAYS - 1)
    start_local = datetime.combine(start_date, datetime.min.time())
    end_local = datetime.combine(end_date + timedelta(days=1), datetime.min.time())
    start_utc = start_local - timedelta(minutes=tz_offset_min)
    end_utc = end_local - timedelta(minutes=tz_offset_min)
    return start_date, end_date, start_utc, end_utc


def _summarize_meals(
    meals: List[Meal], tz_offset_min: int
) -> Tuple[Dict[str, Any], Set[date], Set[date]]:
    """Aggregate meal days, median local times, and late meals."""
    days_by_type: Dict[str, Set[date]] = {t: set() for t in MEAL_TYPES}
    minutes_by_type: Dict[str, List[int]] = {t: [] for t in MEAL_TYPES}
    late_meal_days: Set[date] = set()
    late_meals_count = 0

    for meal in meals:
        local_dt = _to_local_dt(meal.meal_date, tz_offset_min)
        local_day = local_dt.date()
        mtype = (meal.meal_type or "").lower()
        if mtype in days_by_type:
            days_by_type[mtype].add(local_day)
            minutes_by_type[mtype].append(local_dt.hour * 60 + local_dt.minute)
        if local_dt.hour >= LATE_MEAL_HOUR:
            late_meals_count += 1
            late_meal_days.add(local_day)

    summary: Dict[str, Any] = {
        mtype: {
            "days_logged": len(days_by_type[mtype]),
            "typical_time": _median_time_str(minutes_by_type[mtype]),
        }
        for mtype in MEAL_TYPES
    }
    summary["late_meals_count"] = late_meals_count
    return summary, late_meal_days, days_by_type["breakfast"]


def _summarize_water(
    water_logs: List[WaterLog], tz_offset_min: int
) -> Tuple[Dict[str, Any], Dict[date, float]]:
    """Aggregate daily water totals (ml) over the 7-day window."""
    daily_water: Dict[date, float] = defaultdict(float)
    for log in water_logs:
        if (log.unit or "ml").lower() != "ml":
            continue
        local_day = _to_local_dt(log.logged_at, tz_offset_min).date()
        daily_water[local_day] += float(log.quantity)

    days_logged = len(daily_water)
    avg_ml = round(sum(daily_water.values()) / days_logged, 1) if days_logged else 0.0
    days_at_ref = sum(1 for total in daily_water.values() if total >= WATER_REFERENCE_ML)

    return {
        "days_logged": days_logged,
        "avg_ml_on_logged_days": avg_ml,
        "days_at_or_above_reference": days_at_ref,
    }, daily_water


def _summarize_stress(
    stress_entries: List[StressEntry], tz_offset_min: int
) -> Tuple[Dict[str, Any], Set[date]]:
    """Aggregate stress entry counts, average level, and high-stress days."""
    days: Set[date] = set()
    high_days: Set[date] = set()
    total_level = 0

    for entry in stress_entries:
        local_day = _to_local_dt(entry.logged_at, tz_offset_min).date()
        days.add(local_day)
        total_level += entry.level
        if entry.level >= HIGH_STRESS_LEVEL:
            high_days.add(local_day)

    count = len(stress_entries)
    avg_level = round(total_level / count, 1) if count else 0.0
    return {
        "entries": count,
        "days_logged": len(days),
        "avg_level": avg_level,
        "high_level_days": len(high_days),
    }, high_days


def _summarize_symptoms(
    symptom_logs: List[SymptomLog], tz_offset_min: int
) -> Tuple[Dict[str, Any], Dict[date, List[SymptomLog]]]:
    """Aggregate symptom counts by type, days affected, and max severity."""
    by_day: Dict[date, List[SymptomLog]] = defaultdict(list)
    type_counts: Counter = Counter()
    max_sev = 0

    for log in symptom_logs:
        local_day = _to_local_dt(log.logged_at, tz_offset_min).date()
        by_day[local_day].append(log)
        type_counts[log.symptom_type] += 1
        if log.severity is not None and log.severity > max_sev:
            max_sev = log.severity

    return {
        "days_with_symptoms": len(by_day),
        "entries": len(symptom_logs),
        "by_type": dict(type_counts),
        "max_severity": max_sev,
    }, by_day


def _classify_nutrient_label(days_with: int, days_with_meals: int) -> str:
    """Return calm descriptive frequency label for a nutrient group."""
    if days_with_meals < NUTRIENT_MIN_DAYS_WITH_MEALS:
        return "not_enough_data"
    if days_with >= NUTRIENT_OFTEN_DAYS:
        return "often"
    if days_with >= NUTRIENT_SOMETIMES_DAYS:
        return "sometimes"
    return "rarely"


def _summarize_nutrients(meals: List[Meal], tz_offset_min: int) -> Dict[str, Any]:
    """Summarize approximate nutrient-group variety across meals in the 7-day window."""
    meal_days: Set[date] = set()
    items_total = 0
    items_untagged = 0

    days_with_by_key: Dict[str, Set[date]] = {k: set() for k in NUTRIENT_KEYS}
    meals_with_by_key: Dict[str, Set[int]] = {k: set() for k in NUTRIENT_KEYS}
    food_counts_by_key: Dict[str, Counter] = {k: Counter() for k in NUTRIENT_KEYS}

    for meal in meals:
        local_day = _to_local_dt(meal.meal_date, tz_offset_min).date()
        meal_days.add(local_day)

        for item in meal.items:
            items_total += 1
            tags = item.food.get_nutrient_tags_list() if item.food is not None else []
            if not tags:
                items_untagged += 1
                continue
            food_name = item.food_name_snapshot or (item.food.name if item.food else "")
            for tag in tags:
                if tag in days_with_by_key:
                    days_with_by_key[tag].add(local_day)
                    meals_with_by_key[tag].add(meal.id)
                    if food_name:
                        food_counts_by_key[tag][food_name] += 1

    days_with_meals = len(meal_days)
    by_nutrient: Dict[str, Dict[str, Any]] = {}
    for key in NUTRIENT_KEYS:
        d_count = len(days_with_by_key[key])
        top_foods = [
            name for name, _ in food_counts_by_key[key].most_common(NUTRIENT_TOP_FOODS_LIMIT)
        ]
        by_nutrient[key] = {
            "days_with": d_count,
            "meals_with": len(meals_with_by_key[key]),
            "top_foods": top_foods,
            "label": _classify_nutrient_label(d_count, days_with_meals),
        }

    return {
        "days_with_meals": days_with_meals,
        "items_total": items_total,
        "items_untagged": items_untagged,
        "by_nutrient": by_nutrient,
    }


def _build_nutrient_observations(nutrients_summary: Dict[str, Any]) -> List[Dict[str, str]]:
    """Build up to 3 neutral, descriptive nutrient-variety observations."""
    days_with_meals = nutrients_summary["days_with_meals"]
    if days_with_meals < NUTRIENT_MIN_DAYS_WITH_MEALS:
        return []

    by_nutrient = nutrients_summary["by_nutrient"]
    # Pick 3 distinct nutrient groups deterministically:
    # most frequently logged, least frequently logged, and middle/next remaining.
    ordered = sorted(
        NUTRIENT_KEYS,
        key=lambda k: (-by_nutrient[k]["days_with"], NUTRIENT_KEYS.index(k)),
    )
    chosen: List[str] = [ordered[0], ordered[-1], ordered[len(ordered) // 2]]
    seen: Set[str] = set()
    unique_chosen: List[str] = []
    for k in chosen + ordered:
        if k not in seen:
            seen.add(k)
            unique_chosen.append(k)
        if len(unique_chosen) == 3:
            break

    notes: List[Dict[str, str]] = []
    for idx, key in enumerate(unique_chosen, 1):
        display = NUTRIENT_DISPLAY_NAMES[key]
        d_with = by_nutrient[key]["days_with"]
        notes.append({
            "id": f"NU-00{idx}",
            "text": (
                f"{display}-rich foods were logged on {d_with} of "
                f"{days_with_meals} days you logged meals."
            ),
            "level": "info",
        })
    return notes


def _build_patterns(
    symptom_by_day: Dict[date, List[SymptomLog]],
    late_meal_days: Set[date],
    high_stress_days: Set[date],
    daily_water: Dict[date, float],
    breakfast_days: Set[date],
) -> List[Dict[str, Any]]:
    """List same-day factors also logged on each day with symptoms."""
    patterns: List[Dict[str, Any]] = []
    for day in sorted(symptom_by_day.keys()):
        factors: List[str] = []
        if day in late_meal_days:
            factors.append("late_meal")
        if day in high_stress_days:
            factors.append("high_stress")
        if daily_water.get(day, 0.0) < LOW_WATER_THRESHOLD_ML:
            factors.append("water_below_1500")
        if day not in breakfast_days:
            factors.append("breakfast_not_logged")

        patterns.append({
            "date": day.isoformat(),
            "symptoms": [s.symptom_type for s in symptom_by_day[day]],
            "same_day_factors": factors,
        })
    return patterns


def _build_observations(
    total_records: int,
    meals_summary: Dict[str, Any],
    water_summary: Dict[str, Any],
    stress_summary: Dict[str, Any],
    symptoms_summary: Dict[str, Any],
    patterns: List[Dict[str, Any]],
) -> List[Dict[str, str]]:
    """Build descriptive, non-causal observations for the 7-day window."""
    if total_records == 0:
        return [{
            "id": "WK-000",
            "text": (
                "Not enough data yet for weekly insights. Log meals, water, "
                "stress, or symptoms over a few days to see your 7-day summary."
            ),
            "level": "info",
        }]

    observations: List[Dict[str, str]] = []

    b_days = meals_summary["breakfast"]["days_logged"]
    if b_days == 0:
        observations.append({
            "id": "WK-001",
            "text": f"Breakfast was not logged during the last {WINDOW_DAYS} days.",
            "level": "notice",
        })
    else:
        observations.append({
            "id": "WK-001",
            "text": f"Breakfast was logged on {b_days} of the last {WINDOW_DAYS} days.",
            "level": "positive" if b_days >= 5 else "info",
        })

    late_count = meals_summary["late_meals_count"]
    if late_count > 0:
        observations.append({
            "id": "WK-002",
            "text": (
                f"{late_count} meal(s) were logged at or after {LATE_MEAL_HOUR}:00 "
                f"in the last {WINDOW_DAYS} days."
            ),
            "level": "notice",
        })

    w_days = water_summary["days_logged"]
    if w_days == 0:
        observations.append({
            "id": "WK-003",
            "text": f"Water intake was not logged during the last {WINDOW_DAYS} days.",
            "level": "notice",
        })
    else:
        observations.append({
            "id": "WK-003",
            "text": (
                f"Water was logged on {w_days} of {WINDOW_DAYS} days, averaging "
                f"{int(round(water_summary['avg_ml_on_logged_days']))} ml on logged days "
                f"({water_summary['days_at_or_above_reference']} day(s) met the "
                f"{int(WATER_REFERENCE_ML)} ml reference)."
            ),
            "level": "positive" if water_summary["avg_ml_on_logged_days"] >= LOW_WATER_THRESHOLD_ML else "info",
        })

    if stress_summary["entries"] > 0:
        observations.append({
            "id": "WK-004",
            "text": (
                f"Stress was logged on {stress_summary['days_logged']} of {WINDOW_DAYS} days "
                f"(average level {stress_summary['avg_level']}/5; "
                f"{stress_summary['high_level_days']} day(s) at level {HIGH_STRESS_LEVEL} or higher)."
            ),
            "level": "notice" if stress_summary["high_level_days"] > 0 else "info",
        })

    if symptoms_summary["entries"] > 0:
        factor_counts: Counter = Counter()
        for p in patterns:
            for f in p["same_day_factors"]:
                factor_counts[f] += 1
        if factor_counts:
            factor_labels = {
                "late_meal": "late meal",
                "high_stress": "high stress",
                "water_below_1500": "water below 1500 ml",
                "breakfast_not_logged": "breakfast not logged",
            }
            summary_parts = [
                f"{factor_labels.get(k, k)} ({v} day(s))"
                for k, v in factor_counts.most_common()
            ]
            observations.append({
                "id": "WK-005",
                "text": (
                    f"Discomfort was logged on {symptoms_summary['days_with_symptoms']} of "
                    f"{WINDOW_DAYS} days. Same-day factors also logged: "
                    f"{', '.join(summary_parts)}."
                ),
                "level": "notice",
            })
        else:
            observations.append({
                "id": "WK-005",
                "text": (
                    f"Discomfort was logged on {symptoms_summary['days_with_symptoms']} of "
                    f"{WINDOW_DAYS} days."
                ),
                "level": "info",
            })

    return observations


def _build_doctor_nudge(days_with_symptoms: int) -> Dict[str, Any]:
    """Return supportive nudge when symptoms are logged on >= 3 of 7 days."""
    if days_with_symptoms >= DOCTOR_NUDGE_SYMPTOM_DAYS:
        return {
            "show": True,
            "reason": (
                f"Discomfort was logged on {days_with_symptoms} of the last {WINDOW_DAYS} days. "
                "Consider consulting a qualified healthcare professional for persistent symptoms."
            ),
        }
    return {"show": False, "reason": None}


@insights_bp.route("/weekly", methods=["GET"])
@jwt_required()
def get_weekly_insights():
    """Return read-only 7-day habit summary for the authenticated student."""
    identity = get_jwt_identity()
    user = db.session.get(User, int(identity))
    if not user:
        return jsonify({"error": "User not found"}), 401

    date_str = request.args.get("date")
    tz_offset_min = request.args.get("tz_offset", type=int, default=0)
    start_date, end_date, start_utc, end_utc = _resolve_window(date_str, tz_offset_min)

    meals = Meal.query.filter(
        Meal.user_id == user.id,
        Meal.meal_date >= start_utc,
        Meal.meal_date < end_utc,
    ).all()

    water_logs = WaterLog.query.filter(
        WaterLog.user_id == user.id,
        WaterLog.logged_at >= start_utc,
        WaterLog.logged_at < end_utc,
    ).all()

    stress_entries = StressEntry.query.filter(
        StressEntry.user_id == user.id,
        StressEntry.logged_at >= start_utc,
        StressEntry.logged_at < end_utc,
    ).all()

    symptom_logs = SymptomLog.query.filter(
        SymptomLog.user_id == user.id,
        SymptomLog.logged_at >= start_utc,
        SymptomLog.logged_at < end_utc,
    ).all()

    meals_summary, late_meal_days, breakfast_days = _summarize_meals(meals, tz_offset_min)
    water_summary, daily_water = _summarize_water(water_logs, tz_offset_min)
    stress_summary, high_stress_days = _summarize_stress(stress_entries, tz_offset_min)
    symptoms_summary, symptom_by_day = _summarize_symptoms(symptom_logs, tz_offset_min)

    patterns = _build_patterns(
        symptom_by_day, late_meal_days, high_stress_days, daily_water, breakfast_days
    )
    nutrients_summary = _summarize_nutrients(meals, tz_offset_min)
    total_records = len(meals) + len(water_logs) + len(stress_entries) + len(symptom_logs)
    observations = _build_observations(
        total_records, meals_summary, water_summary, stress_summary, symptoms_summary, patterns
    )
    observations.extend(_build_nutrient_observations(nutrients_summary))
    doctor_nudge = _build_doctor_nudge(symptoms_summary["days_with_symptoms"])

    return jsonify({
        "status": "success",
        "window": {
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
            "days": WINDOW_DAYS,
            "tz_offset": tz_offset_min,
        },
        "meals": meals_summary,
        "water": water_summary,
        "stress": stress_summary,
        "symptoms": symptoms_summary,
        "nutrients": nutrients_summary,
        "patterns": patterns,
        "observations": observations,
        "doctor_nudge": doctor_nudge,
        "disclaimer": MEDICAL_DISCLAIMER,
    }), 200
