"""GutGuard Mobile — Database Models (SQLAlchemy).

This file contains the complete, approved 13-table database schema for GutGuard Mobile.
Designed for clarity and maintainability in an MCA student mini-project.

Tables:
 1. roles               - User roles (student, admin)
 2. users               - Registered students and administrators (with token_version)
 3. food_categories     - Organization categories for Indian foods
 4. food_catalogue      - Reference Indian food items (singular table name)
 5. food_aliases        - Regional names and alternative spellings
 6. custom_foods        - Student-submitted foods pending review
 7. meals               - Meal and snack eating occasions
 8. meal_items          - Foods eaten with permanent food_name_snapshot preservation
 9. meal_context_tags   - Eating context reflection tags (stress, boredom, etc.)
10. water_logs          - Daily hydration logs (ml)
11. stress_entries      - Self-reported stress (1-5) with validated tags
12. symptom_logs        - Digestive discomfort awareness journal (non-diagnostic)
13. reminder_settings   - User notification preferences synced with local alarms
"""
from datetime import datetime, timezone
from typing import List, Optional
import sys
from sqlalchemy import event
from werkzeug.security import generate_password_hash, check_password_hash

from .extensions import db

# Ensure both module aliases point to this module in sys.modules
sys.modules.setdefault("app.models", sys.modules[__name__])
sys.modules.setdefault("backend.app.models", sys.modules[__name__])


def utc_now() -> datetime:
    """Return the current time in UTC with timezone awareness."""
    return datetime.now(timezone.utc)


# ============================================================================
# 1. ROLES
# ============================================================================
class Role(db.Model):
    """System role defining permissions. Pre-seeded with 'student' and 'admin'."""
    __tablename__ = "roles"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(32), unique=True, nullable=False)  # 'student' or 'admin'

    # Relationships
    users = db.relationship("User", back_populates="role", lazy="dynamic")

    def __repr__(self) -> str:
        return f"<Role id={self.id} name='{self.name}'>"


# ============================================================================
# 2. USERS
# ============================================================================
class User(db.Model):
    """Registered student and administrator user accounts."""
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    display_name = db.Column(db.String(100), nullable=False)
    student_id = db.Column(db.String(32), unique=True, nullable=True, index=True)
    role_id = db.Column(db.Integer, db.ForeignKey("roles.id"), nullable=False)

    # Token Version: Incremented on logout to instantly invalidate active JWT tokens server-side
    token_version = db.Column(db.Integer, default=1, nullable=False)

    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)
    updated_at = db.Column(db.DateTime, default=utc_now, onupdate=utc_now, nullable=False)

    # Relationships
    role = db.relationship("Role", back_populates="users")
    meals = db.relationship(
        "Meal",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="dynamic",
        order_by="desc(Meal.meal_date)"
    )
    custom_foods = db.relationship(
        "CustomFood",
        back_populates="submitted_by",
        foreign_keys="CustomFood.submitted_by_id",
        cascade="all, delete-orphan",
        lazy="dynamic"
    )
    water_logs = db.relationship(
        "WaterLog",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="dynamic",
        order_by="desc(WaterLog.logged_at)"
    )
    stress_entries = db.relationship(
        "StressEntry",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="dynamic",
        order_by="desc(StressEntry.logged_at)"
    )
    symptom_logs = db.relationship(
        "SymptomLog",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="dynamic",
        order_by="desc(SymptomLog.logged_at)"
    )
    reminder_setting = db.relationship(
        "ReminderSetting",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan"
    )

    def set_password(self, password: str) -> None:
        """Hash and store password."""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        """Verify password against stored hash."""
        return check_password_hash(self.password_hash, password)

    def is_admin(self) -> bool:
        """Check whether user has administrator privileges."""
        return bool(self.role and self.role.name == "admin")

    def __repr__(self) -> str:
        return f"<User id={self.id} email='{self.email}' display_name='{self.display_name}'>"


# ============================================================================
# 3. FOOD CATEGORIES
# ============================================================================
class FoodCategory(db.Model):
    """Classification for organizing Indian food items."""
    __tablename__ = "food_categories"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    description = db.Column(db.Text, nullable=True)
    sort_order = db.Column(db.Integer, default=0, nullable=False)

    # Relationships
    foods = db.relationship("FoodCatalogue", back_populates="category", lazy="dynamic")

    def __repr__(self) -> str:
        return f"<FoodCategory id={self.id} name='{self.name}'>"


# ============================================================================
# 4. FOOD CATALOGUE (Singular table name: food_catalogue)
# ============================================================================
class FoodCatalogue(db.Model):
    """Standard curated reference catalogue of Indian foods."""
    __tablename__ = "food_catalogue"

    ALLOWED_NUTRIENT_TAGS = ("protein", "calcium", "iron", "fibre", "vitamin_c")
    MAX_NUTRIENT_TAGS = 3

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(200), nullable=False)
    name_normalized = db.Column(db.String(200), nullable=False, index=True)
    category_id = db.Column(
        db.Integer,
        db.ForeignKey("food_categories.id", ondelete="SET NULL"),
        nullable=True
    )
    region = db.Column(db.String(100), nullable=True)
    is_vegetarian = db.Column(db.Boolean, nullable=True)
    is_verified = db.Column(db.Boolean, default=True, nullable=False)
    status = db.Column(db.String(20), default="active", nullable=False)  # 'active', 'pending', 'retired'
    nutrient_tags = db.Column(db.String(100), nullable=True)
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)

    # Relationships
    category = db.relationship("FoodCategory", back_populates="foods")
    aliases = db.relationship(
        "FoodAlias",
        back_populates="food",
        cascade="all, delete-orphan",
        lazy="dynamic"
    )
    meal_items = db.relationship(
        "MealItem",
        back_populates="food",
        lazy="dynamic"
    )

    @db.validates("nutrient_tags")
    def validate_nutrient_tags(self, key, value):
        """Validate nutrient_tags is None or comma-separated allowed tags (max 3)."""
        if value is None:
            return None
        if not isinstance(value, str):
            raise ValueError("nutrient_tags must be a comma-separated string or None")
        raw_parts = [p.strip().lower() for p in value.split(",") if p.strip()]
        if not raw_parts:
            return None
        deduped = []
        for tag in raw_parts:
            if tag not in self.ALLOWED_NUTRIENT_TAGS:
                raise ValueError(
                    f"Invalid nutrient tag '{tag}'. Allowed: {self.ALLOWED_NUTRIENT_TAGS}"
                )
            if tag not in deduped:
                deduped.append(tag)
        if len(deduped) > self.MAX_NUTRIENT_TAGS:
            raise ValueError(
                f"At most {self.MAX_NUTRIENT_TAGS} nutrient tags allowed per food; got {len(deduped)}"
            )
        return ",".join(deduped)

    def get_nutrient_tags_list(self) -> list:
        """Return nutrient_tags as a list of valid tag strings."""
        if not self.nutrient_tags:
            return []
        return [
            t.strip().lower()
            for t in self.nutrient_tags.split(",")
            if t.strip().lower() in self.ALLOWED_NUTRIENT_TAGS
        ]

    def __repr__(self) -> str:
        return f"<FoodCatalogue id={self.id} name='{self.name}' status='{self.status}'>"


# ============================================================================
# 5. FOOD ALIASES
# ============================================================================
class FoodAlias(db.Model):
    """Regional names and transliterations mapped to catalogue items."""
    __tablename__ = "food_aliases"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    food_id = db.Column(
        db.Integer,
        db.ForeignKey("food_catalogue.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    alias = db.Column(db.String(200), nullable=False)
    alias_normalized = db.Column(db.String(200), unique=True, nullable=False, index=True)

    # Relationships
    food = db.relationship("FoodCatalogue", back_populates="aliases")

    def __repr__(self) -> str:
        return f"<FoodAlias id={self.id} alias='{self.alias}' food_id={self.food_id}>"


# ============================================================================
# 6. CUSTOM FOODS
# ============================================================================
class CustomFood(db.Model):
    """User-submitted food items not yet in the official catalogue."""
    __tablename__ = "custom_foods"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    submitted_by_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    name = db.Column(db.String(200), nullable=False)
    name_normalized = db.Column(db.String(200), nullable=False, index=True)
    notes = db.Column(db.Text, nullable=True)
    review_status = db.Column(db.String(20), default="pending", nullable=False)  # 'pending', 'approved', 'rejected'
    catalogue_food_id = db.Column(
        db.Integer,
        db.ForeignKey("food_catalogue.id", ondelete="SET NULL"),
        nullable=True
    )
    submitted_at = db.Column(db.DateTime, default=utc_now, nullable=False)
    reviewed_at = db.Column(db.DateTime, nullable=True)

    # Relationships
    submitted_by = db.relationship("User", back_populates="custom_foods", foreign_keys=[submitted_by_id])
    catalogue_food = db.relationship("FoodCatalogue", foreign_keys=[catalogue_food_id])
    meal_items = db.relationship("MealItem", back_populates="custom_food", lazy="dynamic")

    def __repr__(self) -> str:
        return f"<CustomFood id={self.id} name='{self.name}' status='{self.review_status}'>"


# ============================================================================
# 7. MEALS
# ============================================================================
class Meal(db.Model):
    """An eating occasion (breakfast, lunch, dinner, or snack)."""
    __tablename__ = "meals"

    __table_args__ = (
        db.CheckConstraint(
            "hunger_before IS NULL OR (hunger_before >= 1 AND hunger_before <= 5)",
            name="chk_meal_hunger_range",
        ),
        db.CheckConstraint(
            "fullness_after IS NULL OR (fullness_after >= 1 AND fullness_after <= 5)",
            name="chk_meal_fullness_range",
        ),
    )

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    # Allowed meal types: 'breakfast', 'lunch', 'dinner', 'snack'
    meal_type = db.Column(db.String(20), nullable=False)
    meal_date = db.Column(db.DateTime, nullable=False, index=True)  # Stored in UTC
    notes = db.Column(db.Text, nullable=True)
    hunger_before = db.Column(db.SmallInteger, nullable=True)  # Optional 1 to 5
    fullness_after = db.Column(db.SmallInteger, nullable=True)  # Optional 1 to 5
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)
    updated_at = db.Column(db.DateTime, default=utc_now, onupdate=utc_now, nullable=False)

    # Relationships
    user = db.relationship("User", back_populates="meals")
    items = db.relationship(
        "MealItem",
        back_populates="meal",
        cascade="all, delete-orphan",
        lazy="joined"
    )
    context_tags = db.relationship(
        "MealContextTag",
        back_populates="meal",
        cascade="all, delete-orphan",
        lazy="joined"
    )
    stress_entries = db.relationship(
        "StressEntry",
        back_populates="meal",
        lazy="dynamic"
    )

    def __repr__(self) -> str:
        return f"<Meal id={self.id} user_id={self.user_id} type='{self.meal_type}' date={self.meal_date}>"


# ============================================================================
# 8. MEAL ITEMS (Permanent Historical Snapshot Protection)
# ============================================================================
class MealItem(db.Model):
    """Individual food item within a meal.
    
    Historical Preservation Rule:
    Preserves food_name_snapshot, quantity, and unit permanently. If the
    catalogue item or custom food is deleted or retired, the foreign key
    becomes NULL (ON DELETE SET NULL), but the student's historical diary
    record remains 100% intact and readable.
    
    Database Constraint Rule:
    chk_meal_item_food_source ensures food_id and custom_food_id are never
    both populated at the same time. Both being NULL is permitted at the DB
    level so ON DELETE SET NULL on retired foods succeeds without violation.
    Creation-time enforcement (rejecting both NULL on initial insert) is
    guaranteed by the validate_meal_item_before_insert event listener below.
    """
    __tablename__ = "meal_items"

    __table_args__ = (
        db.CheckConstraint(
            "NOT (food_id IS NOT NULL AND custom_food_id IS NOT NULL)",
            name="chk_meal_item_food_source",
        ),
        db.CheckConstraint("quantity > 0", name="chk_meal_item_quantity_positive"),
    )

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    meal_id = db.Column(
        db.Integer,
        db.ForeignKey("meals.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    food_id = db.Column(
        db.Integer,
        db.ForeignKey("food_catalogue.id", ondelete="SET NULL"),
        nullable=True
    )
    custom_food_id = db.Column(
        db.Integer,
        db.ForeignKey("custom_foods.id", ondelete="SET NULL"),
        nullable=True
    )
    # Permanent snapshot captured at time of entry:
    food_name_snapshot = db.Column(db.String(200), nullable=False)
    quantity = db.Column(db.Float, nullable=False)
    unit = db.Column(db.String(50), nullable=False)
    notes = db.Column(db.String(300), nullable=True)

    # Relationships
    meal = db.relationship("Meal", back_populates="items")
    food = db.relationship("FoodCatalogue", back_populates="meal_items")
    custom_food = db.relationship("CustomFood", back_populates="meal_items")

    def __repr__(self) -> str:
        return f"<MealItem id={self.id} meal_id={self.meal_id} name='{self.food_name_snapshot}' qty={self.quantity} {self.unit}>"


@event.listens_for(MealItem, "before_insert")
def validate_meal_item_before_insert(mapper, connection, target):
    """Enforce that newly created meal items reference exactly one food source.
    
    Upon creation (INSERT):
    - Must NOT have both food_id and custom_food_id NULL.
    - Must NOT have both food_id and custom_food_id populated.
    
    Historical note:
    If a referenced FoodCatalogue or CustomFood is later deleted, the database
    executes ON DELETE SET NULL via an UPDATE. This hook triggers exclusively
    on INSERT, ensuring historical snapshot preservation is never blocked.
    """
    has_catalogue = target.food_id is not None or target.food is not None
    has_custom = target.custom_food_id is not None or target.custom_food is not None

    if not has_catalogue and not has_custom:
        raise ValueError(
            "A newly created meal item must reference exactly one food source: "
            "either food_id (catalogue) or custom_food_id (custom). Neither was provided."
        )
    if has_catalogue and has_custom:
        raise ValueError(
            "A meal item cannot reference both a catalogue food (food_id) and a "
            "custom food (custom_food_id) simultaneously."
        )


@event.listens_for(MealItem, "before_update")
def validate_meal_item_before_update(mapper, connection, target):
    """Prevent setting both food references simultaneously on an update."""
    has_catalogue = target.food_id is not None or target.food is not None
    has_custom = target.custom_food_id is not None or target.custom_food is not None

    if has_catalogue and has_custom:
        raise ValueError(
            "A meal item cannot reference both a catalogue food (food_id) and a "
            "custom food (custom_food_id) simultaneously."
        )


# ============================================================================
# 9. MEAL CONTEXT TAGS
# ============================================================================
class MealContextTag(db.Model):
    """Contextual reflection tags for eating occasions (e.g. felt_hungry, stress)."""
    __tablename__ = "meal_context_tags"

    # Predefined approved tags
    ALLOWED_TAGS = {
        "felt_hungry",
        "stress",
        "boredom",
        "cravings",
        "regular_routine",
        "social_outing",
        "other",
        # Student habit & context tags
        "skipped_previous_meal",
        "ate_while_studying",
        "late_night_eating",
        "rushed_eating",
        "caffeine_with_meal",
        "spicy_food",
        "stress_eating",
        "dining_hall_mess",
        "skipped previous meal",
        "ate while studying",
        "late night eating",
        "rushed eating",
        "caffeine with meal",
        "spicy food",
        "stress eating",
        "dining hall / mess",
    }

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    meal_id = db.Column(
        db.Integer,
        db.ForeignKey("meals.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    tag = db.Column(db.String(64), nullable=False)

    # Relationships
    meal = db.relationship("Meal", back_populates="context_tags")

    def __repr__(self) -> str:
        return f"<MealContextTag id={self.id} meal_id={self.meal_id} tag='{self.tag}'>"


# ============================================================================
# 10. WATER LOGS
# ============================================================================
class WaterLog(db.Model):
    """Daily hydration intake logs, tracked in milliliters (ml)."""
    __tablename__ = "water_logs"

    __table_args__ = (
        db.CheckConstraint("quantity > 0", name="chk_water_quantity_positive"),
    )

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    quantity = db.Column(db.Float, nullable=False)
    unit = db.Column(db.String(20), default="ml", nullable=False)
    logged_at = db.Column(db.DateTime, nullable=False, index=True)  # UTC
    notes = db.Column(db.String(300), nullable=True)
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)

    # Relationships
    user = db.relationship("User", back_populates="water_logs")

    def __repr__(self) -> str:
        return f"<WaterLog id={self.id} user_id={self.user_id} qty={self.quantity} {self.unit}>"


# ============================================================================
# 11. STRESS ENTRIES
# ============================================================================
class StressEntry(db.Model):
    """Self-reported stress perception journal (1-5) with validated tags.
    
    Privacy Notice: Strictly personal diary record. Private to the user;
    admin accounts have no browsing or search endpoints for personal stress.
    """
    __tablename__ = "stress_entries"

    __table_args__ = (
        db.CheckConstraint("level >= 1 AND level <= 5", name="chk_stress_level_range"),
    )

    # Approved allowed tags
    ALLOWED_TAGS = {
        "academic",
        "exams",
        "personal",
        "sleep",
        "financial",
        "workload",
        "other"
    }

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    level = db.Column(db.SmallInteger, nullable=False)  # 1 (Very Low) to 5 (Very High)
    tags = db.Column(db.String(255), nullable=True)  # Validated comma-separated string
    note = db.Column(db.String(500), nullable=True)
    meal_id = db.Column(
        db.Integer,
        db.ForeignKey("meals.id", ondelete="SET NULL"),
        nullable=True
    )
    logged_at = db.Column(db.DateTime, nullable=False, index=True)  # UTC
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)

    # Relationships
    user = db.relationship("User", back_populates="stress_entries")
    meal = db.relationship("Meal", back_populates="stress_entries")

    @property
    def tag_list(self) -> List[str]:
        """Return tags as a list of strings."""
        if not self.tags:
            return []
        return [t.strip() for t in self.tags.split(",") if t.strip()]

    @classmethod
    def format_and_validate_tags(cls, tags_input: Optional[List[str]]) -> Optional[str]:
        """Validate, deduplicate, and sort stress tags into a comma-separated string."""
        if not tags_input:
            return None
        valid_set = set()
        for tag in tags_input:
            cleaned = tag.strip().lower()
            if cleaned not in cls.ALLOWED_TAGS:
                raise ValueError(
                    f"Invalid stress tag '{tag}'. Allowed tags: {sorted(cls.ALLOWED_TAGS)}"
                )
            valid_set.add(cleaned)
        return ",".join(sorted(valid_set)) if valid_set else None

    def __repr__(self) -> str:
        return f"<StressEntry id={self.id} user_id={self.user_id} level={self.level} tags='{self.tags}'>"


# ============================================================================
# 12. SYMPTOM LOGS
# ============================================================================
class SymptomLog(db.Model):
    """Self-reported digestive discomfort journal.
    
    Supportive routine awareness only; strictly non-diagnostic.
    Privacy Notice: Strictly personal diary record.
    """
    __tablename__ = "symptom_logs"

    __table_args__ = (
        db.CheckConstraint(
            "severity IS NULL OR (severity >= 1 AND severity <= 5)",
            name="chk_symptom_severity_range",
        ),
    )

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    symptom_type = db.Column(db.String(100), nullable=False)
    severity = db.Column(db.SmallInteger, nullable=True)  # 1 (Mild) to 5 (Severe)
    notes = db.Column(db.Text, nullable=True)
    logged_at = db.Column(db.DateTime, nullable=False, index=True)  # UTC
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)

    # Relationships
    user = db.relationship("User", back_populates="symptom_logs")

    def __repr__(self) -> str:
        return f"<SymptomLog id={self.id} user_id={self.user_id} type='{self.symptom_type}' severity={self.severity}>"


# ============================================================================
# 13. REMINDER SETTINGS
# ============================================================================
class ReminderSetting(db.Model):
    """Student's preferred meal reminder times (synced with local device alarms)."""
    __tablename__ = "reminder_settings"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False
    )
    breakfast_time = db.Column(db.String(5), default="08:00", nullable=False)  # HH:MM
    lunch_time = db.Column(db.String(5), default="13:00", nullable=False)
    dinner_time = db.Column(db.String(5), default="20:00", nullable=False)
    snack_time = db.Column(db.String(5), default="17:00", nullable=False)
    is_enabled = db.Column(db.Boolean, default=True, nullable=False)
    updated_at = db.Column(db.DateTime, default=utc_now, onupdate=utc_now, nullable=False)

    # Relationships
    user = db.relationship("User", back_populates="reminder_setting")

    def __repr__(self) -> str:
        return f"<ReminderSetting id={self.id} user_id={self.user_id} enabled={self.is_enabled}>"
