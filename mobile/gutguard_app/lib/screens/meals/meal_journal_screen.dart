import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import 'package:provider/provider.dart';
import '../../core/constants.dart';
import '../../core/routes.dart';
import '../../core/theme.dart';
import '../../models/meal.dart';
import '../../providers/meal_provider.dart';
import '../stress/stress_screen.dart';
import '../symptoms/symptoms_screen.dart';

/// GutGuard Mobile — Meal Journal Screen.
///
/// Chronological record of student meals, preserving historical food snapshots,
/// context tags, and satiety reflections.

class MealJournalScreen extends StatefulWidget {
  const MealJournalScreen({super.key});

  @override
  State<MealJournalScreen> createState() => _MealJournalScreenState();
}

class _MealJournalScreenState extends State<MealJournalScreen> {
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      _loadJournal();
    });
  }

  Future<void> _loadJournal() async {
    final mealProvider = Provider.of<MealProvider>(context, listen: false);
    await mealProvider.loadJournal();
  }

  Future<void> _confirmDelete(Meal meal) async {
    final confirm = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Delete Meal Record'),
        content: Text(
          'Are you sure you want to delete this ${meal.formattedMealType.toLowerCase()} entry? '
          'This action cannot be undone.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(ctx, false),
            child: const Text('Cancel'),
          ),
          ElevatedButton(
            style: ElevatedButton.styleFrom(
              backgroundColor: AppColors.coralNotice,
              minimumSize: const Size(90, 40),
            ),
            onPressed: () => Navigator.pop(ctx, true),
            child: const Text('Delete'),
          ),
        ],
      ),
    );

    if (confirm == true && mounted) {
      final mealProvider = Provider.of<MealProvider>(context, listen: false);
      final success = await mealProvider.deleteMeal(meal.id);
      if (success && mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text('Meal record deleted.'),
            backgroundColor: AppColors.textPrimary,
          ),
        );
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final mealProvider = context.watch<MealProvider>();
    final meals = mealProvider.journalMeals;
    final initialTab = (ModalRoute.of(context)?.settings.arguments as int?) ?? 0;

    return DefaultTabController(
      length: 3,
      initialIndex: initialTab,
      child: Scaffold(
        appBar: AppBar(
          title: const Text('Student Journals'),
          bottom: const TabBar(
            tabs: [
              Tab(
                icon: Icon(Icons.restaurant_outlined, size: 18),
                text: 'Meals',
              ),
              Tab(
                icon: Icon(Icons.psychology_outlined, size: 18),
                text: 'Stress',
              ),
              Tab(
                icon: Icon(Icons.healing_outlined, size: 18),
                text: 'Symptoms',
              ),
            ],
          ),
          actions: [
            IconButton(
              icon: const Icon(Icons.add),
              tooltip: 'Log Meal',
              onPressed: () async {
                await Navigator.pushNamed(context, AppRoutes.logMeal);
                _loadJournal();
              },
            ),
          ],
        ),
        body: TabBarView(
          children: [
            _buildMealJournalBody(mealProvider, meals),
            const StressScreen(isEmbedded: true),
            const SymptomsScreen(isEmbedded: true),
          ],
        ),
      ),
    );
  }

  Widget _buildMealJournalBody(MealProvider mealProvider, List<Meal> meals) {
    return RefreshIndicator(
      color: AppColors.primary,
      onRefresh: _loadJournal,
      child: mealProvider.isLoadingJournal
          ? const Center(child: CircularProgressIndicator())
          : meals.isEmpty
              ? Center(
                  child: Padding(
                    padding: const EdgeInsets.all(32.0),
                    child: Column(
                      mainAxisAlignment: MainAxisAlignment.center,
                      children: [
                        Container(
                          width: 64,
                          height: 64,
                          decoration: BoxDecoration(
                            color: AppColors.surfaceSubtle,
                            borderRadius: BorderRadius.circular(16),
                          ),
                          child: const Icon(
                            Icons.menu_book_outlined,
                            color: AppColors.primary,
                            size: 36,
                          ),
                        ),
                        const SizedBox(height: 16),
                        Text(
                          'No Meals Recorded Yet',
                          style: Theme.of(context).textTheme.headlineSmall,
                        ),
                        const SizedBox(height: 8),
                        const Text(
                          'Logging your meals helps identify dietary habits, irregular schedules, and eating patterns.',
                          textAlign: TextAlign.center,
                          style: TextStyle(color: AppColors.textSecondary, fontSize: 13),
                        ),
                        const SizedBox(height: 20),
                        ElevatedButton.icon(
                          onPressed: () async {
                            await Navigator.pushNamed(context, AppRoutes.logMeal);
                            _loadJournal();
                          },
                          icon: const Icon(Icons.add),
                          label: const Text('Log Your First Meal'),
                        ),
                      ],
                    ),
                  ),
                )
              : ListView.builder(
                  padding: const EdgeInsets.all(16.0),
                  itemCount: meals.length + 1,
                  itemBuilder: (context, index) {
                    if (index == meals.length) {
                      // Bottom Medical Boundary Notice
                      return Padding(
                        padding: const EdgeInsets.only(top: 12.0, bottom: 24.0),
                        child: Container(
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
                      );
                    }

                    final meal = meals[index];
                    return _buildMealCard(meal);
                  },
                ),
    );
  }

  Widget _buildMealCard(Meal meal) {
    final dateFormatted = DateFormat('EEE, d MMM yyyy • h:mm a').format(meal.mealTime);

    return Card(
      margin: const EdgeInsets.only(bottom: 12.0),
      child: Padding(
        padding: const EdgeInsets.all(16.0),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // Header Row: Type pill, Date/Time, Delete button
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Row(
                  children: [
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                      decoration: BoxDecoration(
                        color: _getMealColor(meal.mealType).withOpacity(0.12),
                        borderRadius: BorderRadius.circular(8),
                      ),
                      child: Row(
                        children: [
                          Icon(
                            _getMealIcon(meal.mealType),
                            size: 16,
                            color: _getMealColor(meal.mealType),
                          ),
                          const SizedBox(width: 6),
                          Text(
                            meal.formattedMealType,
                            style: TextStyle(
                              color: _getMealColor(meal.mealType),
                              fontWeight: FontWeight.bold,
                              fontSize: 12,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
                IconButton(
                  icon: const Icon(Icons.delete_outline, size: 20, color: AppColors.textSecondary),
                  tooltip: 'Delete meal',
                  onPressed: () => _confirmDelete(meal),
                ),
              ],
            ),
            const SizedBox(height: 6),
            Text(
              dateFormatted,
              style: const TextStyle(fontSize: 12, color: AppColors.textSecondary, fontWeight: FontWeight.w500),
            ),
            const SizedBox(height: 12),
            const Divider(height: 1),
            const SizedBox(height: 10),

            // Food Items List
            const Text(
              'Foods Consumed:',
              style: TextStyle(fontWeight: FontWeight.w600, fontSize: 13),
            ),
            const SizedBox(height: 6),
            ...meal.items.map((item) {
              return Padding(
                padding: const EdgeInsets.symmetric(vertical: 2.0),
                child: Row(
                  children: [
                    const Icon(Icons.check, size: 14, color: AppColors.primary),
                    const SizedBox(width: 8),
                    Expanded(
                      child: Text(
                        item.foodNameSnapshot,
                        style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w500),
                      ),
                    ),
                    Text(
                      '${item.quantity % 1 == 0 ? item.quantity.toInt() : item.quantity} ${item.unit}',
                      style: const TextStyle(fontSize: 12, color: AppColors.textSecondary),
                    ),
                  ],
                ),
              );
            }),

            // Appetite & Satiety section
            if (meal.hungerBefore != null || meal.fullnessAfter != null) ...[
              const SizedBox(height: 10),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                decoration: BoxDecoration(
                  color: AppColors.surfaceSubtle,
                  borderRadius: BorderRadius.circular(8),
                ),
                child: Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    if (meal.hungerBefore != null)
                      Text(
                        'Hunger: ${meal.hungerBefore}/5',
                        style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w500),
                      ),
                    if (meal.hungerBefore != null && meal.fullnessAfter != null)
                      const Text('  •  ', style: TextStyle(color: AppColors.textSecondary)),
                    if (meal.fullnessAfter != null)
                      Text(
                        'Fullness: ${meal.fullnessAfter}/5',
                        style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w500),
                      ),
                  ],
                ),
              ),
            ],

            // Context Tags
            if (meal.contextTags.isNotEmpty) ...[
              const SizedBox(height: 10),
              Wrap(
                spacing: 6,
                runSpacing: 4,
                children: meal.contextTags.map((tag) {
                  return Container(
                    padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                    decoration: BoxDecoration(
                      color: AppColors.surface,
                      borderRadius: BorderRadius.circular(6),
                      border: Border.all(color: AppColors.borderDecorative),
                    ),
                    child: Text(
                      tag,
                      style: const TextStyle(fontSize: 11, color: AppColors.textSecondary),
                    ),
                  );
                }).toList(),
              ),
            ],

            // Notes
            if (meal.notes != null && meal.notes!.isNotEmpty) ...[
              const SizedBox(height: 8),
              Text(
                'Note: ${meal.notes}',
                style: const TextStyle(
                  fontSize: 12,
                  fontStyle: FontStyle.italic,
                  color: AppColors.textSecondary,
                ),
              ),
            ],
          ],
        ),
      ),
    );
  }

  Color _getMealColor(String type) {
    switch (type.toLowerCase()) {
      case 'breakfast':
        return AppColors.primary;
      case 'lunch':
        return AppColors.amberAlert;
      case 'dinner':
        return const Color(0xFF4C1D95); // Deep Indigo
      case 'snack':
      default:
        return AppColors.waterBlue;
    }
  }

  IconData _getMealIcon(String type) {
    switch (type.toLowerCase()) {
      case 'breakfast':
        return Icons.wb_sunny_outlined;
      case 'lunch':
        return Icons.lunch_dining_outlined;
      case 'dinner':
        return Icons.nightlight_round_outlined;
      case 'snack':
      default:
        return Icons.cookie_outlined;
    }
  }
}

