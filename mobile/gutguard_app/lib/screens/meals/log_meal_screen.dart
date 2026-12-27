import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import 'package:provider/provider.dart';
import '../../core/constants.dart';
import '../../core/theme.dart';
import '../../models/meal.dart';
import '../../providers/meal_provider.dart';
import '../../widgets/nutrient_tag_chips.dart';
import 'food_search_dialog.dart';

/// GutGuard Mobile — Log Meal Screen.
///
/// Enables comprehensive logging of student meal occasions,
/// food snapshots, satiety ratings, and behavioral context tags.

class LogMealScreen extends StatefulWidget {
  final String? initialMealType;
  const LogMealScreen({super.key, this.initialMealType});

  @override
  State<LogMealScreen> createState() => _LogMealScreenState();
}

class _LogMealScreenState extends State<LogMealScreen> {
  String _selectedMealType = 'breakfast';
  DateTime _selectedDateTime = DateTime.now();
  int _hungerBefore = 3;
  int _fullnessAfter = 3;
  final _notesController = TextEditingController();

  final List<MealItemEntry> _items = [];
  final Set<String> _selectedContextTags = {};

  static const List<String> _availableContextTags = [
    'Skipped previous meal',
    'Ate while studying',
    'Late night eating',
    'Rushed eating',
    'Caffeine with meal',
    'Spicy food',
    'Stress eating',
    'Dining hall / Mess',
  ];

  @override
  void initState() {
    super.initState();
    const validTypes = {'breakfast', 'lunch', 'snack', 'dinner'};
    if (widget.initialMealType != null && validTypes.contains(widget.initialMealType)) {
      _selectedMealType = widget.initialMealType!;
    } else {
      _autoDetectMealType();
    }
  }

  @override
  void dispose() {
    _notesController.dispose();
    super.dispose();
  }

  void _autoDetectMealType() {
    final hour = DateTime.now().hour;
    if (hour >= 5 && hour < 11) {
      _selectedMealType = 'breakfast';
    } else if (hour >= 11 && hour < 16) {
      _selectedMealType = 'lunch';
    } else if (hour >= 16 && hour < 19) {
      _selectedMealType = 'snack';
    } else {
      _selectedMealType = 'dinner';
    }
  }

  Future<void> _pickDateTime() async {
    final pickedDate = await showDatePicker(
      context: context,
      initialDate: _selectedDateTime.isAfter(DateTime.now()) ? DateTime.now() : _selectedDateTime,
      firstDate: DateTime.now().subtract(const Duration(days: 30)),
      lastDate: DateTime.now(),
    );

    if (pickedDate != null && mounted) {
      final pickedTime = await showTimePicker(
        context: context,
        initialTime: TimeOfDay.fromDateTime(_selectedDateTime),
      );

      if (pickedTime != null && mounted) {
        setState(() {
          _selectedDateTime = DateTime(
            pickedDate.year,
            pickedDate.month,
            pickedDate.day,
            pickedTime.hour,
            pickedTime.minute,
          );
        });
      }
    }
  }

  Future<void> _openFoodSearch() async {
    final MealItemEntry? result = await Navigator.push(
      context,
      MaterialPageRoute(builder: (_) => const FoodSearchScreen()),
    );

    if (result != null && mounted) {
      setState(() {
        _items.add(result);
      });
    }
  }

  Future<void> _saveMeal() async {
    if (_selectedDateTime.isAfter(DateTime.now().add(const Duration(minutes: 5)))) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Meal time cannot be in the future.'),
          backgroundColor: AppColors.amberAlert,
        ),
      );
      return;
    }
    if (_items.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Please add at least one food item to this meal.'),
          backgroundColor: AppColors.amberAlert,
        ),
      );
      return;
    }

    final mealProvider = Provider.of<MealProvider>(context, listen: false);
    final success = await mealProvider.createMeal(
      mealType: _selectedMealType,
      mealTime: _selectedDateTime,
      hungerBefore: _hungerBefore,
      fullnessAfter: _fullnessAfter,
      notes: _notesController.text.trim(),
      items: _items,
      contextTags: _selectedContextTags.toList(),
    );

    if (success && mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Meal logged successfully!'),
          backgroundColor: AppColors.primary,
        ),
      );
      Navigator.pop(context);
    }
  }

  @override
  Widget build(BuildContext context) {
    final mealProvider = context.watch<MealProvider>();

    return Scaffold(
      appBar: AppBar(
        title: const Text('Log Meal'),
        actions: [
          TextButton(
            onPressed: mealProvider.isSavingMeal ? null : _saveMeal,
            child: mealProvider.isSavingMeal
                ? const SizedBox(
                    width: 18,
                    height: 18,
                    child: CircularProgressIndicator(strokeWidth: 2, color: AppColors.primary),
                  )
                : const Text(
                    'Save',
                    style: TextStyle(
                      fontWeight: FontWeight.bold,
                      fontSize: 16,
                      color: AppColors.primary,
                    ),
                  ),
          ),
        ],
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16.0),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            // Error Notice Banner
            if (mealProvider.errorMessage != null) ...[
              Container(
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: const Color(0xFFFFF1F2),
                  borderRadius: BorderRadius.circular(12),
                  border: Border.all(color: AppColors.coralNotice.withOpacity(0.5), width: 1),
                ),
                child: Text(
                  mealProvider.errorMessage!,
                  style: const TextStyle(color: AppColors.coralNotice, fontSize: 13),
                ),
              ),
              const SizedBox(height: 16),
            ],

            // Meal Type Segmented Selector
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16.0),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Meal Type',
                      style: Theme.of(context).textTheme.headlineSmall,
                    ),
                    const SizedBox(height: 12),
                    Wrap(
                      spacing: 8,
                      runSpacing: 8,
                      children: [
                        _buildMealTypeChip('Breakfast', 'breakfast', Icons.wb_sunny_outlined),
                        _buildMealTypeChip('Lunch', 'lunch', Icons.lunch_dining_outlined),
                        _buildMealTypeChip('Dinner', 'dinner', Icons.nightlight_round_outlined),
                        _buildMealTypeChip('Snack', 'snack', Icons.cookie_outlined),
                      ],
                    ),
                    const SizedBox(height: 14),
                    const Divider(height: 1),
                    const SizedBox(height: 14),
                    // Date & Time Selector
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        const Row(
                          children: [
                            Icon(Icons.access_time, size: 20, color: AppColors.textSecondary),
                            SizedBox(width: 8),
                            Text('Time of Meal', style: TextStyle(fontWeight: FontWeight.w500)),
                          ],
                        ),
                        InkWell(
                          onTap: _pickDateTime,
                          borderRadius: BorderRadius.circular(8),
                          child: Padding(
                            padding: const EdgeInsets.symmetric(horizontal: 8.0, vertical: 4.0),
                            child: Text(
                              DateFormat('MMM d, h:mm a').format(_selectedDateTime),
                              style: const TextStyle(
                                color: AppColors.primary,
                                fontWeight: FontWeight.bold,
                                decoration: TextDecoration.underline,
                              ),
                            ),
                          ),
                        ),
                      ],
                    ),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 16),

            // Foods Consumed Card
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16.0),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Text(
                          'Foods Consumed (${_items.length})',
                          style: Theme.of(context).textTheme.headlineSmall,
                        ),
                        TextButton.icon(
                          onPressed: _openFoodSearch,
                          icon: const Icon(Icons.add, size: 18),
                          label: const Text('Add Food'),
                        ),
                      ],
                    ),
                    const SizedBox(height: 8),
                    if (_items.isEmpty)
                      Container(
                        padding: const EdgeInsets.all(20),
                        alignment: Alignment.center,
                        decoration: BoxDecoration(
                          color: AppColors.surfaceSubtle,
                          borderRadius: BorderRadius.circular(12),
                          border: Border.all(color: AppColors.borderDecorative),
                        ),
                        child: Column(
                          children: [
                            const Icon(Icons.add_shopping_cart, size: 36, color: AppColors.primary),
                            const SizedBox(height: 8),
                            const Text(
                              'No food items added yet.',
                              style: TextStyle(fontWeight: FontWeight.w500),
                            ),
                            const SizedBox(height: 4),
                            const Text(
                              'Tap "Add Food" to search Indian dishes or add a custom item.',
                              textAlign: TextAlign.center,
                              style: TextStyle(fontSize: 12, color: AppColors.textSecondary),
                            ),
                          ],
                        ),
                      )
                    else
                      ListView.separated(
                        shrinkWrap: true,
                        physics: const NeverScrollableScrollPhysics(),
                        itemCount: _items.length,
                        separatorBuilder: (_, __) => const Divider(height: 12),
                        itemBuilder: (context, index) {
                          final item = _items[index];
                          return ListTile(
                            contentPadding: EdgeInsets.zero,
                            leading: Container(
                              width: 36,
                              height: 36,
                              decoration: BoxDecoration(
                                color: AppColors.surfaceSubtle,
                                borderRadius: BorderRadius.circular(8),
                              ),
                              child: const Icon(Icons.fastfood_outlined, color: AppColors.primary, size: 20),
                            ),
                            title: Text(
                              item.foodNameSnapshot,
                              style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 14),
                            ),
                            subtitle: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              mainAxisSize: MainAxisSize.min,
                              children: [
                                Text(
                                  '${item.quantity % 1 == 0 ? item.quantity.toInt() : item.quantity} ${item.unit}',
                                  style: const TextStyle(fontSize: 12, color: AppColors.textSecondary),
                                ),
                                if (item.nutrientTags.isNotEmpty)
                                  NutrientTagChips(tags: item.nutrientTags),
                              ],
                            ),
                            trailing: IconButton(
                              icon: const Icon(Icons.delete_outline, color: AppColors.coralNotice, size: 20),
                              tooltip: 'Remove',
                              onPressed: () {
                                setState(() {
                                  _items.removeAt(index);
                                });
                              },
                            ),
                          );
                        },
                      ),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 16),

            // Appetite & Satiety Ratings
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16.0),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Appetite & Satiety',
                      style: Theme.of(context).textTheme.headlineSmall,
                    ),
                    const SizedBox(height: 12),
                    Text(
                      'Hunger Before Eating: $_hungerBefore / 5',
                      style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w500),
                    ),
                    Slider(
                      value: _hungerBefore.toDouble(),
                      min: 1,
                      max: 5,
                      divisions: 4,
                      activeColor: AppColors.primary,
                      label: '$_hungerBefore',
                      onChanged: (val) {
                        setState(() {
                          _hungerBefore = val.round();
                        });
                      },
                    ),
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: const [
                        Text('1 - Not hungry', style: TextStyle(fontSize: 11, color: AppColors.textSecondary)),
                        Text('5 - Starving', style: TextStyle(fontSize: 11, color: AppColors.textSecondary)),
                      ],
                    ),
                    const SizedBox(height: 16),
                    Text(
                      'Fullness After Eating: $_fullnessAfter / 5',
                      style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w500),
                    ),
                    Slider(
                      value: _fullnessAfter.toDouble(),
                      min: 1,
                      max: 5,
                      divisions: 4,
                      activeColor: AppColors.primary,
                      label: '$_fullnessAfter',
                      onChanged: (val) {
                        setState(() {
                          _fullnessAfter = val.round();
                        });
                      },
                    ),
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: const [
                        Text('1 - Still hungry', style: TextStyle(fontSize: 11, color: AppColors.textSecondary)),
                        Text('5 - Overfull / Stuffed', style: TextStyle(fontSize: 11, color: AppColors.textSecondary)),
                      ],
                    ),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 16),

            // Meal Context Tags
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16.0),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Student Meal Context',
                      style: Theme.of(context).textTheme.headlineSmall,
                    ),
                    const SizedBox(height: 4),
                    const Text(
                      'Identify habits that may influence digestive comfort.',
                      style: TextStyle(fontSize: 12, color: AppColors.textSecondary),
                    ),
                    const SizedBox(height: 12),
                    Wrap(
                      spacing: 8,
                      runSpacing: 8,
                      children: _availableContextTags.map((tag) {
                        final isSelected = _selectedContextTags.contains(tag);
                        return FilterChip(
                          label: Text(tag),
                          selected: isSelected,
                          onSelected: (selected) {
                            setState(() {
                              if (selected) {
                                _selectedContextTags.add(tag);
                              } else {
                                _selectedContextTags.remove(tag);
                              }
                            });
                          },
                        );
                      }).toList(),
                    ),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 16),

            // Meal Notes
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16.0),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Notes (Optional)',
                      style: Theme.of(context).textTheme.headlineSmall,
                    ),
                    const SizedBox(height: 10),
                    TextField(
                      controller: _notesController,
                      maxLines: 2,
                      decoration: const InputDecoration(
                        hintText: 'e.g., Ate fast between morning lectures, shared food with friends...',
                      ),
                    ),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 24),

            // Save Meal Primary Button
            ElevatedButton(
              onPressed: mealProvider.isSavingMeal ? null : _saveMeal,
              child: mealProvider.isSavingMeal
                  ? const SizedBox(
                      height: 20,
                      width: 20,
                      child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white),
                    )
                  : const Text('Save Meal Record'),
            ),
            const SizedBox(height: 20),

            // Non-Diagnostic Medical Boundary Footnote
            Container(
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: AppColors.surface,
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: AppColors.borderDecorative),
              ),
              child: const Text(
                AppConstants.medicalDisclaimer,
                textAlign: TextAlign.center,
                style: TextStyle(
                  fontSize: 10,
                  color: AppColors.textSecondary,
                  height: 1.4,
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildMealTypeChip(String label, String value, IconData icon) {
    final isSelected = _selectedMealType == value;
    return ChoiceChip(
      avatar: Icon(
        icon,
        size: 18,
        color: isSelected ? Colors.white : AppColors.primary,
      ),
      label: Text(label),
      selected: isSelected,
      onSelected: (_) {
        setState(() {
          _selectedMealType = value;
        });
      },
    );
  }
}

