import 'dart:convert';
import '../models/food_item.dart';
import 'api_client.dart';

/// GutGuard Mobile — Food Catalogue Service.
///
/// Interfaces with Indian food database search, category listings,
/// and student custom food submission.

class CategoryItem {
  final int id;
  final String name;
  final String slug;
  final int foodCount;

  const CategoryItem({
    required this.id,
    required this.name,
    required this.slug,
    this.foodCount = 0,
  });

  factory CategoryItem.fromJson(Map<String, dynamic> json) {
    return CategoryItem(
      id: json['id'] as int,
      name: json['name'] as String? ?? '',
      slug: json['slug'] as String? ?? '',
      foodCount: json['food_count'] as int? ?? 0,
    );
  }
}

class CatalogueService {
  /// Search Indian food catalogue and custom foods by query and/or category
  static Future<List<FoodItem>> searchFoods({
    String query = '',
    int? categoryId,
    String? categorySlug,
  }) async {
    final queryParams = <String>[];
    if (query.trim().isNotEmpty) {
      queryParams.add('q=${Uri.encodeComponent(query.trim())}');
    }
    if (categoryId != null) {
      queryParams.add('category_id=$categoryId');
    } else if (categorySlug != null && categorySlug.isNotEmpty) {
      queryParams.add('category=${Uri.encodeComponent(categorySlug)}');
    }

    final queryString = queryParams.isNotEmpty ? '?${queryParams.join('&')}' : '';
    final response = await ApiClient.get('/catalogue/search$queryString', requireAuth: true);

    if (response.statusCode == 200) {
      final data = jsonDecode(response.body) as Map<String, dynamic>;
      final results = data['results'] as List<dynamic>? ?? [];
      return results.map((item) => FoodItem.fromJson(item as Map<String, dynamic>)).toList();
    } else {
      throw Exception('Failed to search foods');
    }
  }

  /// Get all food categories
  static Future<List<CategoryItem>> getCategories() async {
    final response = await ApiClient.get('/catalogue/categories', requireAuth: true);
    if (response.statusCode == 200) {
      final data = jsonDecode(response.body) as Map<String, dynamic>;
      final list = data['categories'] as List<dynamic>? ?? [];
      return list.map((item) => CategoryItem.fromJson(item as Map<String, dynamic>)).toList();
    } else {
      throw Exception('Failed to load categories');
    }
  }

  /// Create a student custom food entry
  static Future<FoodItem> createCustomFood({
    required String name,
    required String categoryName,
    String servingUnit = 'serving',
    int? spiceLevel,
  }) async {
    final response = await ApiClient.post(
      '/catalogue/custom-food',
      body: {
        'name': name.trim(),
        'category_name': categoryName.trim(),
        'serving_unit': servingUnit.trim(),
        if (spiceLevel != null) 'spice_level': spiceLevel,
      },
      requireAuth: true,
    );

    final data = jsonDecode(response.body) as Map<String, dynamic>;
    if (response.statusCode == 201) {
      return FoodItem.fromJson(data['custom_food'] as Map<String, dynamic>);
    } else {
      throw Exception(data['error'] ?? 'Failed to create custom food');
    }
  }

  /// Get student's custom foods
  static Future<List<FoodItem>> getCustomFoods() async {
    final response = await ApiClient.get('/catalogue/custom-food', requireAuth: true);
    if (response.statusCode == 200) {
      final data = jsonDecode(response.body) as Map<String, dynamic>;
      final list = data['custom_foods'] as List<dynamic>? ?? [];
      return list.map((item) => FoodItem.fromJson(item as Map<String, dynamic>)).toList();
    } else {
      throw Exception('Failed to load custom foods');
    }
  }
}

