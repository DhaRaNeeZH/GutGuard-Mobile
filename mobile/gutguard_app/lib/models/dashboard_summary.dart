/// GutGuard Mobile — Dashboard Summary Model.
///
/// Models real-time aggregated metrics returned by GET /api/dashboard/summary.

class MealStatusInfo {
  final bool logged;
  final int count;
  final String? latestTime;

  const MealStatusInfo({
    required this.logged,
    this.count = 0,
    this.latestTime,
  });

  factory MealStatusInfo.fromJson(Map<String, dynamic> json) {
    return MealStatusInfo(
      logged: json['logged'] as bool? ?? false,
      count: json['count'] as int? ?? 0,
      latestTime: json['latest_time'] as String?,
    );
  }
}

class RecentMealSummary {
  final int id;
  final String mealType;
  final DateTime mealTime;
  final int itemCount;
  final List<String> foodNames;

  const RecentMealSummary({
    required this.id,
    required this.mealType,
    required this.mealTime,
    required this.itemCount,
    this.foodNames = const [],
  });

  factory RecentMealSummary.fromJson(Map<String, dynamic> json) {
    return RecentMealSummary(
      id: json['id'] as int,
      mealType: json['meal_type'] as String? ?? 'meal',
      mealTime: _parseUtcToLocal(json['meal_time'] ?? json['meal_date']) ?? DateTime.now(),
      itemCount: json['item_count'] as int? ?? 0,
      foodNames: (json['food_names'] as List<dynamic>?)
              ?.map((e) => e.toString())
              .toList() ??
          const [],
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

  String get formattedMealType {
    if (mealType.isEmpty) return 'Meal';
    return mealType[0].toUpperCase() + mealType.substring(1).toLowerCase();
  }
}

class HabitSnapshot {
  final double waterLoggedMl;
  final double waterTargetMl;
  final bool stressLoggedToday;
  final int activeSymptomsCount;

  const HabitSnapshot({
    this.waterLoggedMl = 0.0,
    this.waterTargetMl = 2500.0,
    this.stressLoggedToday = false,
    this.activeSymptomsCount = 0,
  });

  factory HabitSnapshot.fromJson(Map<String, dynamic> json) {
    return HabitSnapshot(
      waterLoggedMl: (json['water_logged_ml'] as num?)?.toDouble() ?? 0.0,
      waterTargetMl: (json['water_target_ml'] as num?)?.toDouble() ?? 2500.0,
      stressLoggedToday: json['stress_logged_today'] as bool? ?? false,
      activeSymptomsCount: json['active_symptoms_count'] as int? ?? 0,
    );
  }
}

class DashboardSummary {
  final String date;
  final String userName;
  final Map<String, MealStatusInfo> todayMeals;
  final List<RecentMealSummary> recentMeals;
  final int totalMealsLogged;
  final HabitSnapshot habitSnapshot;

  const DashboardSummary({
    required this.date,
    required this.userName,
    required this.todayMeals,
    required this.recentMeals,
    required this.totalMealsLogged,
    required this.habitSnapshot,
  });

  factory DashboardSummary.fromJson(Map<String, dynamic> json) {
    final todayMap = <String, MealStatusInfo>{};
    if (json['today_meals'] is Map<String, dynamic>) {
      (json['today_meals'] as Map<String, dynamic>).forEach((key, val) {
        if (val is Map<String, dynamic>) {
          todayMap[key] = MealStatusInfo.fromJson(val);
        }
      });
    }

    final recentList = <RecentMealSummary>[];
    if (json['recent_meals'] is List) {
      for (final item in json['recent_meals']) {
        if (item is Map<String, dynamic>) {
          recentList.add(RecentMealSummary.fromJson(item));
        }
      }
    }

    final userData = json['user'] as Map<String, dynamic>?;
    final userDisplayName = userData?['display_name'] as String? ?? 'Student';

    return DashboardSummary(
      date: json['date'] as String? ?? '',
      userName: userDisplayName,
      todayMeals: todayMap,
      recentMeals: recentList,
      totalMealsLogged: json['total_meals_logged'] as int? ?? 0,
      habitSnapshot: json['habit_snapshot'] != null
          ? HabitSnapshot.fromJson(json['habit_snapshot'] as Map<String, dynamic>)
          : const HabitSnapshot(),
    );
  }
}

