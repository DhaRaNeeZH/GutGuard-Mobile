import 'dart:convert';
import 'package:shared_preferences/shared_preferences.dart';
import '../models/food_item.dart';

/// Persists the most recently selected foods locally for quick re-logging.
class RecentFoodsService {
  static const String _storageKey = 'recent_foods_v1';
  static const int maxItems = 5;

  Future<List<FoodItem>> loadRecentFoods() async {
    final prefs = await SharedPreferences.getInstance();
    final rawList = prefs.getStringList(_storageKey) ?? const [];
    final items = <FoodItem>[];
    for (final raw in rawList) {
      try {
        final decoded = jsonDecode(raw) as Map<String, dynamic>;
        items.add(FoodItem.fromJson(decoded));
      } catch (_) {
        // Ignore corrupted entries rather than breaking food search.
      }
    }
    return items;
  }

  Future<List<FoodItem>> recordFood(FoodItem food) async {
    final prefs = await SharedPreferences.getInstance();
    final existing = await loadRecentFoods();
    final updated = <FoodItem>[
      food,
      ...existing.where(
        (item) => !(item.id == food.id && item.isCustom == food.isCustom),
      ),
    ];
    final trimmed = updated.take(maxItems).toList();
    await prefs.setStringList(
      _storageKey,
      trimmed.map((item) => jsonEncode(item.toJson())).toList(),
    );
    return trimmed;
  }

  Future<void> clearRecentFoods() async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.remove(_storageKey);
  }
}
