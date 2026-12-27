import 'dart:convert';
import '../models/meal.dart';
import 'api_client.dart';

/// GutGuard Mobile — Meal Service.
///
/// Handles CRUD operations for student meals, snapshots, and context tags.

class MealService {
  /// Fetch student meal history with optional date filtering
  static Future<List<Meal>> getMeals({String? date, String? mealType, int limit = 50}) async {
    final queryParams = <String>['limit=$limit'];
    if (date != null && date.isNotEmpty) {
      queryParams.add('date=$date');
    }
    if (mealType != null && mealType.isNotEmpty) {
      queryParams.add('meal_type=$mealType');
    }

    final endpoint = '/meals?${queryParams.join('&')}';
    final response = await ApiClient.get(endpoint, requireAuth: true);

    if (response.statusCode == 200) {
      final data = jsonDecode(response.body) as Map<String, dynamic>;
      final list = data['meals'] as List<dynamic>? ?? [];
      return list.map((item) => Meal.fromJson(item as Map<String, dynamic>)).toList();
    } else {
      throw Exception('Failed to load meals');
    }
  }

  /// Fetch a single meal by ID
  static Future<Meal> getMealById(int id) async {
    final response = await ApiClient.get('/meals/$id', requireAuth: true);
    if (response.statusCode == 200) {
      final data = jsonDecode(response.body) as Map<String, dynamic>;
      return Meal.fromJson(data['meal'] as Map<String, dynamic>);
    } else {
      throw Exception('Failed to load meal details');
    }
  }

  /// Create a new meal with food item snapshots and context tags
  static Future<Meal> createMeal({
    required String mealType,
    required DateTime mealTime,
    int? hungerBefore,
    int? fullnessAfter,
    String? notes,
    required List<MealItemEntry> items,
    List<String> contextTags = const [],
  }) async {
    final body = {
      'meal_type': mealType,
      'meal_time': mealTime.toUtc().toIso8601String(),
      if (hungerBefore != null) 'hunger_before': hungerBefore,
      if (fullnessAfter != null) 'fullness_after': fullnessAfter,
      if (notes != null && notes.isNotEmpty) 'notes': notes,
      'items': items.map((e) => e.toJson()).toList(),
      'context_tags': contextTags,
    };

    final response = await ApiClient.post('/meals', body: body, requireAuth: true);
    final data = jsonDecode(response.body) as Map<String, dynamic>;

    if (response.statusCode == 201) {
      return Meal.fromJson(data['meal'] as Map<String, dynamic>);
    } else {
      throw Exception(data['error'] ?? 'Failed to log meal');
    }
  }

  /// Delete a meal record
  static Future<bool> deleteMeal(int id) async {
    final response = await ApiClient.delete('/meals/$id', requireAuth: true);
    if (response.statusCode == 200) {
      return true;
    } else {
      final data = jsonDecode(response.body) as Map<String, dynamic>;
      throw Exception(data['error'] ?? 'Failed to delete meal');
    }
  }
}

