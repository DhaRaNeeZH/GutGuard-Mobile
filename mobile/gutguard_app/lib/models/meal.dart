/// GutGuard Mobile — Meal & Meal Item Models.
///
/// Encapsulates meal records, food snapshots, and behavioral context tags.

class MealItemEntry {
  final int? id;
  final int? foodId;
  final int? customFoodId;
  final String foodNameSnapshot;
  final double quantity;
  final String unit;
  final List<String> nutrientTags;

  const MealItemEntry({
    this.id,
    this.foodId,
    this.customFoodId,
    required this.foodNameSnapshot,
    required this.quantity,
    required this.unit,
    this.nutrientTags = const [],
  });

  factory MealItemEntry.fromJson(Map<String, dynamic> json) {
    return MealItemEntry(
      id: json['id'] as int?,
      foodId: json['food_id'] as int?,
      customFoodId: json['custom_food_id'] as int?,
      foodNameSnapshot: json['food_name_snapshot'] as String? ?? 'Unknown food',
      quantity: (json['quantity'] as num?)?.toDouble() ?? 1.0,
      unit: json['unit'] as String? ?? 'serving',
      nutrientTags: (json['nutrient_tags'] as List<dynamic>?)
              ?.map((e) => e.toString())
              .toList() ??
          const [],
    );
  }

  Map<String, dynamic> toJson() {
    final map = <String, dynamic>{
      'food_name_snapshot': foodNameSnapshot,
      'quantity': quantity,
      'unit': unit,
    };
    if (foodId != null) map['food_id'] = foodId;
    if (customFoodId != null) map['custom_food_id'] = customFoodId;
    return map;
  }
}

class Meal {
  final int id;
  final int userId;
  final String mealType; // 'breakfast', 'lunch', 'dinner', 'snack'
  final DateTime mealTime;
  final int? hungerBefore;
  final int? fullnessAfter;
  final String? notes;
  final List<MealItemEntry> items;
  final List<String> contextTags;
  final DateTime? createdAt;

  const Meal({
    required this.id,
    required this.userId,
    required this.mealType,
    required this.mealTime,
    this.hungerBefore,
    this.fullnessAfter,
    this.notes,
    this.items = const [],
    this.contextTags = const [],
    this.createdAt,
  });

  factory Meal.fromJson(Map<String, dynamic> json) {
    return Meal(
      id: json['id'] as int,
      userId: json['user_id'] as int? ?? 0,
      mealType: json['meal_type'] as String? ?? 'breakfast',
      mealTime: _parseUtcToLocal(json['meal_date'] ?? json['meal_time']) ?? DateTime.now(),
      hungerBefore: json['hunger_before'] as int?,
      fullnessAfter: json['fullness_after'] as int?,
      notes: json['notes'] as String?,
      items: (json['items'] as List<dynamic>?)
              ?.map((item) => MealItemEntry.fromJson(item as Map<String, dynamic>))
              .toList() ??
          const [],
      contextTags: (json['context_tags'] as List<dynamic>?)
              ?.map((tag) => tag.toString())
              .toList() ??
          const [],
      createdAt: _parseUtcToLocal(json['created_at']),
    );
  }

  static DateTime? _parseUtcToLocal(dynamic raw) {
    if (raw is! String) return null;
    final trimmed = raw.trim();
    if (trimmed.isEmpty) return null;
    final tIdx = trimmed.indexOf('T');
    final timePart = tIdx >= 0 ? trimmed.substring(tIdx + 1) : trimmed;
    final hasTz = trimmed.endsWith('Z') ||
        trimmed.endsWith('z') ||
        timePart.contains('+') ||
        timePart.contains('-');
    final normalized = hasTz ? trimmed : '${trimmed}Z';
    return DateTime.tryParse(normalized)?.toLocal();
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'user_id': userId,
      'meal_type': mealType,
      'meal_time': mealTime.toUtc().toIso8601String(),
      'hunger_before': hungerBefore,
      'fullness_after': fullnessAfter,
      'notes': notes,
      'items': items.map((e) => e.toJson()).toList(),
      'context_tags': contextTags,
    };
  }

  String get formattedMealType {
    if (mealType.isEmpty) return 'Meal';
    return mealType[0].toUpperCase() + mealType.substring(1).toLowerCase();
  }
}

