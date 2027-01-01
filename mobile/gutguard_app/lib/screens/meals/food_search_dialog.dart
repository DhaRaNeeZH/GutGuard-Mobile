import 'dart:async';
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../core/theme.dart';
import '../../models/food_item.dart';
import '../../models/meal.dart';
import '../../providers/meal_provider.dart';
import '../../services/recent_foods_service.dart';
import '../../widgets/nutrient_tag_chips.dart';

/// GutGuard Mobile — Food Search & Selection Sheet/Screen.
///
/// Enables fast search across 120+ Indian catalogue foods, Tamil/English aliases,
/// categories, and custom food creation fallback.

class FoodSearchScreen extends StatefulWidget {
  const FoodSearchScreen({super.key});

  @override
  State<FoodSearchScreen> createState() => _FoodSearchScreenState();
}

class _FoodSearchScreenState extends State<FoodSearchScreen> {
  final _searchController = TextEditingController();
  final _recentFoodsService = RecentFoodsService();
  Timer? _debounceTimer;
  int? _selectedCategoryId;
  List<FoodItem> _recentFoods = const [];

  @override
  void initState() {
    super.initState();
    _loadRecentFoods();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      final mealProvider = Provider.of<MealProvider>(context, listen: false);
      mealProvider.loadCategories();
      mealProvider.searchCatalogue('');
    });
  }

  Future<void> _loadRecentFoods() async {
    final recent = await _recentFoodsService.loadRecentFoods();
    if (mounted) {
      setState(() => _recentFoods = recent);
    }
  }

  @override
  void dispose() {
    _searchController.dispose();
    _debounceTimer?.cancel();
    super.dispose();
  }

  void _onSearchChanged(String query) {
    _debounceTimer?.cancel();
    _debounceTimer = Timer(const Duration(milliseconds: 300), () {
      final mealProvider = Provider.of<MealProvider>(context, listen: false);
      mealProvider.searchCatalogue(query, categoryId: _selectedCategoryId);
    });
  }

  void _selectCategory(int? categoryId) {
    setState(() {
      _selectedCategoryId = categoryId;
    });
    final mealProvider = Provider.of<MealProvider>(context, listen: false);
    mealProvider.searchCatalogue(_searchController.text, categoryId: _selectedCategoryId);
  }

  Future<void> _selectFoodItem(FoodItem food) async {
    final entry = await _showQuantityDialog(food);
    if (entry != null) {
      await _recentFoodsService.recordFood(food);
      if (mounted) {
        Navigator.pop(context, entry);
      }
    }
  }

  Future<MealItemEntry?> _showQuantityDialog(FoodItem food) async {
    final qtyController = TextEditingController(text: '1.0');
    final unitController = TextEditingController(text: food.servingUnit);
    String? qtyError;

    return showDialog<MealItemEntry>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (context, setDialogState) => AlertDialog(
          title: Text(
            food.name,
            style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 18),
          ),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                'Category: ${food.categoryName}',
                style: const TextStyle(color: AppColors.textSecondary, fontSize: 13),
              ),
              if (food.spiceLevel != null) ...[
                const SizedBox(height: 4),
                Row(
                  children: [
                    const Text('Spice Level: ', style: TextStyle(fontSize: 12, color: AppColors.textSecondary)),
                    ...List.generate(
                      food.spiceLevel!,
                      (_) => const Icon(Icons.local_fire_department, size: 14, color: AppColors.coralNotice),
                    ),
                  ],
                ),
              ],
              const SizedBox(height: 16),
              Row(
                children: [
                  Expanded(
                    flex: 2,
                    child: TextField(
                      controller: qtyController,
                      keyboardType: const TextInputType.numberWithOptions(decimal: true),
                      decoration: InputDecoration(
                        labelText: 'Quantity',
                        hintText: '1.0',
                        errorText: qtyError,
                      ),
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    flex: 3,
                    child: TextField(
                      controller: unitController,
                      decoration: const InputDecoration(
                        labelText: 'Unit',
                        hintText: 'serving',
                      ),
                    ),
                  ),
                ],
              ),
            ],
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(ctx, null),
              child: const Text('Cancel'),
            ),
            ElevatedButton(
              style: ElevatedButton.styleFrom(
                minimumSize: const Size(100, 42),
              ),
              onPressed: () {
                final qty = double.tryParse(qtyController.text.trim());
                if (qty == null || qty <= 0) {
                  setDialogState(() => qtyError = 'Must be > 0');
                  return;
                }
                final unit = unitController.text.trim().isEmpty ? food.servingUnit : unitController.text.trim();

                final entry = MealItemEntry(
                  foodId: food.isCustom ? null : food.id,
                  customFoodId: food.isCustom ? food.id : null,
                  foodNameSnapshot: food.name,
                  quantity: qty,
                  unit: unit,
                  nutrientTags: food.nutrientTags,
                );
                Navigator.pop(ctx, entry);
              },
              child: const Text('Add to Meal'),
            ),
          ],
        ),
      ),
    );
  }

  Future<void> _showCustomFoodDialog() async {
    final nameController = TextEditingController(text: _searchController.text.trim());
    final categoryController = TextEditingController(text: 'General');
    final unitController = TextEditingController(text: 'serving');
    int spiceLevel = 1;

    String? nameError;

    final createdFood = await showDialog<FoodItem>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (context, setDialogState) => AlertDialog(
          title: const Text('Add Custom Food'),
          content: SingleChildScrollView(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  'Cannot find what you ate? Save a custom dish to your personal library.',
                  style: TextStyle(fontSize: 12, color: AppColors.textSecondary),
                ),
                const SizedBox(height: 14),
                TextField(
                  controller: nameController,
                  decoration: InputDecoration(
                    labelText: 'Food Name *',
                    hintText: 'e.g., Grandmother Rasam',
                    errorText: nameError,
                  ),
                ),
                const SizedBox(height: 12),
                TextField(
                  controller: categoryController,
                  decoration: const InputDecoration(
                    labelText: 'Category',
                    hintText: 'e.g., Soups & Rasams',
                  ),
                ),
                const SizedBox(height: 12),
                TextField(
                  controller: unitController,
                  decoration: const InputDecoration(
                    labelText: 'Default Unit',
                    hintText: 'cup / bowl / plate',
                  ),
                ),
                const SizedBox(height: 12),
                Row(
                  children: [
                    const Text('Spice Level: ', style: TextStyle(fontSize: 13)),
                    DropdownButton<int>(
                      value: spiceLevel,
                      items: const [
                        DropdownMenuItem(value: 0, child: Text('0 - None')),
                        DropdownMenuItem(value: 1, child: Text('1 - Mild')),
                        DropdownMenuItem(value: 2, child: Text('2 - Medium')),
                        DropdownMenuItem(value: 3, child: Text('3 - High')),
                      ],
                      onChanged: (val) {
                        if (val != null) {
                          setDialogState(() {
                            spiceLevel = val;
                          });
                        }
                      },
                    ),
                  ],
                ),
              ],
            ),
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(ctx, null),
              child: const Text('Cancel'),
            ),
            ElevatedButton(
              style: ElevatedButton.styleFrom(
                minimumSize: const Size(120, 42),
              ),
              onPressed: () async {
                final name = nameController.text.trim();
                if (name.isEmpty) {
                  setDialogState(() => nameError = 'Please enter a food name');
                  return;
                }

                final mealProvider = Provider.of<MealProvider>(context, listen: false);
                final food = await mealProvider.createCustomFood(
                  name: name,
                  categoryName: categoryController.text.trim().isEmpty ? 'General' : categoryController.text.trim(),
                  servingUnit: unitController.text.trim().isEmpty ? 'serving' : unitController.text.trim(),
                  spiceLevel: spiceLevel,
                );
                if (ctx.mounted) {
                  Navigator.pop(ctx, food);
                }
              },
              child: const Text('Save Food'),
            ),
          ],
        ),
      ),
    );

    if (createdFood != null && mounted) {
      await _selectFoodItem(createdFood);
    }
  }

  @override
  Widget build(BuildContext context) {
    final mealProvider = context.watch<MealProvider>();
    final results = mealProvider.searchResults;

    return Scaffold(
      appBar: AppBar(
        title: const Text('Search Food Catalogue'),
      ),
      body: Column(
        children: [
          // Search Input Bar
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 16.0, vertical: 8.0),
            child: TextField(
              controller: _searchController,
              autofocus: true,
              onChanged: _onSearchChanged,
              decoration: InputDecoration(
                hintText: 'Search food (e.g., dosa, idli, thayir sadam)...',
                prefixIcon: const Icon(Icons.search),
                suffixIcon: _searchController.text.isNotEmpty
                    ? IconButton(
                        icon: const Icon(Icons.clear),
                        onPressed: () {
                          _searchController.clear();
                          _onSearchChanged('');
                        },
                      )
                    : null,
              ),
            ),
          ),

          // Category Chips Horizontal Scroll
          if (mealProvider.categories.isNotEmpty)
            SizedBox(
              height: 42,
              child: ListView(
                scrollDirection: Axis.horizontal,
                padding: const EdgeInsets.symmetric(horizontal: 16.0),
                children: [
                  ChoiceChip(
                    label: const Text('All Categories'),
                    selected: _selectedCategoryId == null,
                    onSelected: (_) => _selectCategory(null),
                  ),
                  const SizedBox(width: 8),
                  ...mealProvider.categories.map((cat) {
                    final isSelected = _selectedCategoryId == cat.id;
                    return Padding(
                      padding: const EdgeInsets.only(right: 8.0),
                      child: ChoiceChip(
                        label: Text(cat.name),
                        selected: isSelected,
                        onSelected: (_) => _selectCategory(isSelected ? null : cat.id),
                      ),
                    );
                  }),
                ],
              ),
            ),

          const Divider(height: 16),

          // Results List, Browse Categories (when empty), or Custom fallback
          Expanded(
            child: mealProvider.isSearching
                ? const Center(child: CircularProgressIndicator())
                : (_searchController.text.trim().isEmpty &&
                        _selectedCategoryId == null &&
                        mealProvider.categories.isNotEmpty)
                    ? ListView(
                        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
                        children: [
                          if (_recentFoods.isNotEmpty) ...[
                            const Padding(
                              padding: EdgeInsets.only(bottom: 8),
                              child: Text(
                                'Recent Foods',
                                style: TextStyle(
                                  fontSize: 13,
                                  fontWeight: FontWeight.bold,
                                  color: AppColors.textSecondary,
                                ),
                              ),
                            ),
                            Wrap(
                              spacing: 8,
                              runSpacing: 8,
                              children: _recentFoods.map((food) {
                                return ActionChip(
                                  avatar: const Icon(
                                    Icons.history,
                                    size: 16,
                                    color: AppColors.primary,
                                  ),
                                  label: Text(food.name),
                                  onPressed: () => _selectFoodItem(food),
                                );
                              }).toList(),
                            ),
                            const SizedBox(height: 16),
                          ],
                          const Padding(
                            padding: EdgeInsets.only(bottom: 8),
                            child: Text(
                              'Browse by Category',
                              style: TextStyle(
                                fontSize: 13,
                                fontWeight: FontWeight.bold,
                                color: AppColors.textSecondary,
                              ),
                            ),
                          ),
                          ...mealProvider.categories.map((cat) {
                            return Card(
                              margin: const EdgeInsets.only(bottom: 8),
                              child: ListTile(
                                leading: const Icon(Icons.restaurant_menu_outlined, color: AppColors.primary),
                                title: Text(cat.name, style: const TextStyle(fontWeight: FontWeight.w600)),
                                subtitle: Text('${cat.foodCount} items', style: const TextStyle(fontSize: 12)),
                                trailing: const Icon(Icons.chevron_right),
                                onTap: () => _selectCategory(cat.id),
                              ),
                            );
                          }),
                        ],
                      )
                    : results.isEmpty
                    ? Center(
                        child: Padding(
                          padding: const EdgeInsets.all(24.0),
                          child: Column(
                            mainAxisAlignment: MainAxisAlignment.center,
                            children: [
                              const Icon(Icons.search_off, size: 48, color: AppColors.textSecondary),
                              const SizedBox(height: 12),
                              Text(
                                'No matching foods found for "${_searchController.text}"',
                                textAlign: TextAlign.center,
                                style: const TextStyle(fontWeight: FontWeight.w500),
                              ),
                              const SizedBox(height: 16),
                              ElevatedButton.icon(
                                onPressed: _showCustomFoodDialog,
                                icon: const Icon(Icons.add),
                                label: const Text('Add as Custom Food'),
                              ),
                            ],
                          ),
                        ),
                      )
                    : ListView.separated(
                        itemCount: results.length + 1,
                        separatorBuilder: (_, __) => const Divider(height: 1),
                        itemBuilder: (context, index) {
                          if (index == results.length) {
                            // "Add Custom Food" Footer tile
                            return Padding(
                              padding: const EdgeInsets.all(16.0),
                              child: OutlinedButton.icon(
                                onPressed: _showCustomFoodDialog,
                                icon: const Icon(Icons.add),
                                label: const Text("Can't find your food? Add custom food"),
                              ),
                            );
                          }

                          final food = results[index];
                          return ListTile(
                            title: Text(
                              food.name,
                              style: const TextStyle(fontWeight: FontWeight.w600),
                            ),
                            subtitle: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              mainAxisSize: MainAxisSize.min,
                              children: [
                                Text(
                                  food.aliases.isNotEmpty
                                      ? '${food.categoryName} • Also called: ${food.aliases.join(", ")}'
                                      : food.categoryName,
                                  style: const TextStyle(fontSize: 12, color: AppColors.textSecondary),
                                  maxLines: 1,
                                  overflow: TextOverflow.ellipsis,
                                ),
                                if (food.nutrientTags.isNotEmpty)
                                  NutrientTagChips(tags: food.nutrientTags),
                              ],
                            ),
                            trailing: Container(
                              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                              decoration: BoxDecoration(
                                color: food.isCustom ? AppColors.surfaceSubtle : AppColors.surface,
                                borderRadius: BorderRadius.circular(12),
                                border: Border.all(color: AppColors.borderDecorative),
                              ),
                              child: Text(
                                food.servingUnit,
                                style: const TextStyle(fontSize: 11, color: AppColors.primary, fontWeight: FontWeight.bold),
                              ),
                            ),
                            onTap: () => _selectFoodItem(food),
                          );
                        },
                      ),
          ),
        ],
      ),
    );
  }
}

