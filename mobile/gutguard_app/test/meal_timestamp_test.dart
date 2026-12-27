import 'package:flutter_test/flutter_test.dart';
import 'package:gutguard_app/models/dashboard_summary.dart';
import 'package:gutguard_app/models/meal.dart';

void main() {
  test('Meal.toJson serializes meal_time in UTC (ending with Z)', () {
    final localTime = DateTime(2026, 12, 3, 21, 44, 0);
    final meal = Meal(
      id: 1,
      userId: 1,
      mealType: 'dinner',
      mealTime: localTime,
      items: const [],
    );

    final json = meal.toJson();
    final serialized = json['meal_time'] as String;

    expect(serialized.endsWith('Z'), isTrue);
    expect(DateTime.parse(serialized).isUtc, isTrue);
  });

  test('Meal.fromJson parses meal_date and converts naive/explicit UTC to local', () {
    final expectedLocal = DateTime.utc(2026, 12, 16, 2, 50, 0).toLocal();

    final fromNaive = Meal.fromJson({
      'id': 42,
      'user_id': 2,
      'meal_type': 'breakfast',
      'meal_date': '2026-12-16T02:50:00',
      'created_at': '2026-12-16T02:55:00',
    });

    final fromZ = Meal.fromJson({
      'id': 43,
      'user_id': 2,
      'meal_type': 'breakfast',
      'meal_date': '2026-12-16T02:50:00Z',
    });

    final fromOffset = Meal.fromJson({
      'id': 44,
      'user_id': 2,
      'meal_type': 'breakfast',
      'meal_date': '2026-12-16T02:50:00+00:00',
    });

    expect(fromNaive.mealTime.isUtc, isFalse);
    expect(fromNaive.mealTime, expectedLocal);
    expect(fromZ.mealTime, expectedLocal);
    expect(fromOffset.mealTime, expectedLocal);
    expect(fromNaive.createdAt, DateTime.utc(2026, 12, 16, 2, 55, 0).toLocal());
  });

  test('RecentMealSummary.fromJson matches Meal.fromJson for backend UTC timestamps', () {
    final expectedLocal = DateTime.utc(2026, 12, 16, 2, 50, 0).toLocal();

    final meal = Meal.fromJson({
      'id': 42,
      'user_id': 2,
      'meal_type': 'breakfast',
      'meal_date': '2026-12-16T02:50:00',
    });

    final summary = RecentMealSummary.fromJson({
      'id': 42,
      'meal_type': 'breakfast',
      'meal_time': '2026-12-16T02:50:00',
      'meal_date': '2026-12-16T02:50:00',
      'item_count': 1,
      'food_names': ['Idli'],
    });

    expect(summary.mealTime.isUtc, isFalse);
    expect(summary.mealTime, expectedLocal);
    expect(summary.mealTime, meal.mealTime);
  });
}
