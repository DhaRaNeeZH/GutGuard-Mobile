/// GutGuard Mobile — Food Item Model.
///
/// Models both standard Indian catalogue foods and user-created custom foods.

class FoodItem {
  final int id;
  final String name;
  final String categoryName;
  final String servingUnit;
  final double? servingGrams;
  final int? spiceLevel;
  final List<String> aliases;
  final List<String> nutrientTags;
  final bool isCustom;

  const FoodItem({
    required this.id,
    required this.name,
    required this.categoryName,
    this.servingUnit = 'serving',
    this.servingGrams,
    this.spiceLevel,
    this.aliases = const [],
    this.nutrientTags = const [],
    this.isCustom = false,
  });

  factory FoodItem.fromJson(Map<String, dynamic> json) {
    return FoodItem(
      id: json['id'] as int,
      name: json['name'] as String? ?? '',
      categoryName: json['category_name'] as String? ?? 'General',
      servingUnit: json['serving_unit'] as String? ?? 'serving',
      servingGrams: json['serving_grams'] != null
          ? (json['serving_grams'] as num).toDouble()
          : null,
      spiceLevel: json['spice_level'] as int?,
      aliases: (json['aliases'] as List<dynamic>?)
              ?.map((e) => e.toString())
              .toList() ??
          const [],
      nutrientTags: (json['nutrient_tags'] as List<dynamic>?)
              ?.map((e) => e.toString())
              .toList() ??
          const [],
      isCustom: json['is_custom'] as bool? ?? false,
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'name': name,
      'category_name': categoryName,
      'serving_unit': servingUnit,
      'serving_grams': servingGrams,
      'spice_level': spiceLevel,
      'aliases': aliases,
      'nutrient_tags': nutrientTags,
      'is_custom': isCustom,
    };
  }
}

