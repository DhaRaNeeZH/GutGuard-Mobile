import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import 'package:provider/provider.dart';
import '../../core/constants.dart';
import '../../core/routes.dart';
import '../../core/theme.dart';
import '../../models/dashboard_summary.dart';
import '../../providers/auth_provider.dart';
import '../../providers/meal_provider.dart';

/// GutGuard Mobile — Dashboard Screen.
///
/// Central hub showing real-time student routine metrics, today's meal status,
/// and quick logging actions.

class DashboardScreen extends StatefulWidget {
  const DashboardScreen({super.key});

  @override
  State<DashboardScreen> createState() => _DashboardScreenState();
}

class _DashboardScreenState extends State<DashboardScreen> {
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      _loadDashboardData();
    });
  }

  Future<void> _loadDashboardData() async {
    final mealProvider = Provider.of<MealProvider>(context, listen: false);
    await mealProvider.loadDashboard();
  }

  Future<void> _logout() async {
    final confirm = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Sign Out'),
        content: const Text('Are you sure you want to sign out of GutGuard?'),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(ctx, false),
            child: const Text('Cancel'),
          ),
          ElevatedButton(
            style: ElevatedButton.styleFrom(
              backgroundColor: AppColors.coralNotice,
              minimumSize: const Size(80, 40),
            ),
            onPressed: () => Navigator.pop(ctx, true),
            child: const Text('Sign Out'),
          ),
        ],
      ),
    );

    if (confirm == true && mounted) {
      final auth = Provider.of<AuthProvider>(context, listen: false);
      await auth.logout();
      if (mounted) {
        Navigator.pushNamedAndRemoveUntil(context, AppRoutes.login, (route) => false);
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final auth = context.watch<AuthProvider>();
    final mealProvider = context.watch<MealProvider>();
    final summary = mealProvider.dashboardSummary;

    final displayName = auth.currentUser?.displayName ?? summary?.userName ?? 'Student';
    final formattedDate = DateFormat('EEEE, d MMMM yyyy').format(DateTime.now());

    return Scaffold(
      appBar: AppBar(
        title: Row(
          children: [
            Container(
              padding: const EdgeInsets.all(6),
              decoration: BoxDecoration(
                color: AppColors.surfaceSubtle,
                borderRadius: BorderRadius.circular(10),
              ),
              child: const Icon(Icons.shield_outlined, color: AppColors.primary, size: 22),
            ),
            const SizedBox(width: 10),
            const Text('GutGuard'),
          ],
        ),
        actions: [
          IconButton(
            icon: const Icon(Icons.history_outlined),
            tooltip: 'Meal Journal',
            onPressed: () => Navigator.pushNamed(context, AppRoutes.mealJournal),
          ),
          IconButton(
            icon: const Icon(Icons.logout_outlined),
            tooltip: 'Sign Out',
            onPressed: _logout,
          ),
        ],
      ),
      body: RefreshIndicator(
        color: AppColors.primary,
        onRefresh: _loadDashboardData,
        child: SingleChildScrollView(
          physics: const AlwaysScrollableScrollPhysics(),
          padding: const EdgeInsets.all(16.0),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              // Greeting Banner Card
              Card(
                color: AppColors.surfaceSubtle,
                child: Padding(
                  padding: const EdgeInsets.all(18.0),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'Hello, $displayName 👋',
                        style: Theme.of(context).textTheme.headlineMedium?.copyWith(
                              color: AppColors.primary,
                              fontWeight: FontWeight.bold,
                            ),
                      ),
                      const SizedBox(height: 6),
                      Text(
                        formattedDate,
                        style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                              color: AppColors.textSecondary,
                              fontWeight: FontWeight.w500,
                            ),
                      ),
                      const SizedBox(height: 10),
                      const Text(
                        'Consistent eating routines reduce digestive discomfort during student life.',
                        style: TextStyle(fontSize: 12, color: AppColors.textPrimary),
                      ),
                    ],
                  ),
                ),
              ),
              const SizedBox(height: 16),

              // Today's Meal Status Overview Card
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
                            "Today's Meals",
                            style: Theme.of(context).textTheme.headlineSmall,
                          ),
                          Text(
                            summary != null
                                ? '${_countLoggedMeals(summary.todayMeals)} / 4 logged'
                                : 'Loading...',
                            style: const TextStyle(
                              fontSize: 12,
                              color: AppColors.primary,
                              fontWeight: FontWeight.bold,
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: 14),
                      Row(
                        children: [
                          Expanded(child: _buildMealStatusCard('Breakfast', Icons.wb_sunny_outlined, summary?.todayMeals['breakfast'])),
                          const SizedBox(width: 8),
                          Expanded(child: _buildMealStatusCard('Lunch', Icons.lunch_dining_outlined, summary?.todayMeals['lunch'])),
                        ],
                      ),
                      const SizedBox(height: 8),
                      Row(
                        children: [
                          Expanded(child: _buildMealStatusCard('Dinner', Icons.nightlight_round_outlined, summary?.todayMeals['dinner'])),
                          const SizedBox(width: 8),
                          Expanded(child: _buildMealStatusCard('Snacks', Icons.cookie_outlined, summary?.todayMeals['snack'])),
                        ],
                      ),
                    ],
                  ),
                ),
              ),
              const SizedBox(height: 16),

              // Quick Logging Action Buttons
              Row(
                children: [
                  Expanded(
                    child: ElevatedButton.icon(
                      onPressed: () async {
                        await Navigator.pushNamed(context, AppRoutes.logMeal);
                        _loadDashboardData();
                      },
                      icon: const Icon(Icons.add_circle_outline),
                      label: const Text('Log a Meal'),
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: OutlinedButton.icon(
                      onPressed: () => Navigator.pushNamed(context, AppRoutes.mealJournal),
                      icon: const Icon(Icons.menu_book_outlined),
                      label: const Text('Meal Journal'),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 16),

              // Habit Awareness (Hydration & Stress Snapshot)
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(16.0),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'Daily Habit Snapshot',
                        style: Theme.of(context).textTheme.headlineSmall,
                      ),
                      const SizedBox(height: 12),
                      Row(
                        children: [
                          // Hydration Preview
                          Expanded(
                            child: InkWell(
                              borderRadius: BorderRadius.circular(12),
                              onTap: () async {
                                await Navigator.pushNamed(context, AppRoutes.water);
                                _loadDashboardData();
                              },
                              child: Container(
                                padding: const EdgeInsets.all(12),
                                decoration: BoxDecoration(
                                  color: AppColors.surface,
                                  borderRadius: BorderRadius.circular(12),
                                  border: Border.all(color: AppColors.borderDecorative),
                                ),
                                child: Column(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    const Row(
                                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                                      children: [
                                        Row(
                                          children: [
                                            Icon(Icons.water_drop_outlined, color: AppColors.waterBlue, size: 18),
                                            SizedBox(width: 6),
                                            Text(
                                              'Water Logged',
                                              style: TextStyle(fontSize: 12, fontWeight: FontWeight.bold, color: AppColors.textSecondary),
                                            ),
                                          ],
                                        ),
                                        Icon(Icons.chevron_right, size: 16, color: AppColors.textSecondary),
                                      ],
                                    ),
                                    const SizedBox(height: 6),
                                    Text(
                                      '${summary?.habitSnapshot.waterLoggedMl.toInt() ?? 0} ml',
                                      style: const TextStyle(
                                        fontSize: 16,
                                        fontWeight: FontWeight.bold,
                                        color: AppColors.waterBlue,
                                      ),
                                    ),
                                    const SizedBox(height: 2),
                                    Text(
                                      'Reference: ${summary?.habitSnapshot.waterTargetMl.toInt() ?? 2500} ml',
                                      style: const TextStyle(fontSize: 10, color: AppColors.textSecondary),
                                    ),
                                  ],
                                ),
                              ),
                            ),
                          ),
                          const SizedBox(width: 10),
                          // Stress Snapshot
                          Expanded(
                            child: InkWell(
                              borderRadius: BorderRadius.circular(12),
                              onTap: () async {
                                await Navigator.pushNamed(context, AppRoutes.stress);
                                _loadDashboardData();
                              },
                              child: Container(
                                padding: const EdgeInsets.all(12),
                                decoration: BoxDecoration(
                                  color: AppColors.surface,
                                  borderRadius: BorderRadius.circular(12),
                                  border: Border.all(color: AppColors.borderDecorative),
                                ),
                                child: Column(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    const Row(
                                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                                      children: [
                                        Row(
                                          children: [
                                            Icon(Icons.psychology_outlined, color: AppColors.amberAlert, size: 18),
                                            SizedBox(width: 6),
                                            Text(
                                              'Stress Level',
                                              style: TextStyle(fontSize: 12, fontWeight: FontWeight.bold, color: AppColors.textSecondary),
                                            ),
                                          ],
                                        ),
                                        Icon(Icons.chevron_right, size: 16, color: AppColors.textSecondary),
                                      ],
                                    ),
                                    const SizedBox(height: 6),
                                    Text(
                                      (summary?.habitSnapshot.stressLoggedToday ?? false) ? 'Logged Today' : 'Not Logged',
                                      style: TextStyle(
                                        fontSize: 14,
                                        fontWeight: FontWeight.bold,
                                        color: (summary?.habitSnapshot.stressLoggedToday ?? false)
                                            ? AppColors.primary
                                            : AppColors.textSecondary,
                                      ),
                                    ),
                                    const SizedBox(height: 2),
                                    const Text(
                                      'Tap to view / log stress',
                                      style: TextStyle(fontSize: 10, color: AppColors.textSecondary),
                                    ),
                                  ],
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

              // Recent Meals Activity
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
                            'Recent Meals',
                            style: Theme.of(context).textTheme.headlineSmall,
                          ),
                          if (summary != null && summary.recentMeals.isNotEmpty)
                            TextButton(
                              onPressed: () => Navigator.pushNamed(context, AppRoutes.mealJournal),
                              child: const Text('View All', style: TextStyle(fontSize: 12, color: AppColors.primary)),
                            ),
                        ],
                      ),
                      const SizedBox(height: 8),
                      if (mealProvider.isLoadingDashboard)
                        const Center(
                          child: Padding(
                            padding: EdgeInsets.all(24.0),
                            child: CircularProgressIndicator(),
                          ),
                        )
                      else if (summary == null || summary.recentMeals.isEmpty)
                        Container(
                          padding: const EdgeInsets.all(20),
                          alignment: Alignment.center,
                          child: Column(
                            children: [
                              Icon(Icons.restaurant_outlined, size: 40, color: AppColors.textSecondary.withOpacity(0.5)),
                              const SizedBox(height: 8),
                              const Text(
                                'No meals logged yet today.',
                                style: TextStyle(color: AppColors.textSecondary, fontWeight: FontWeight.w500),
                              ),
                              const SizedBox(height: 4),
                              const Text(
                                'Tap "Log a Meal" to record your food and habits.',
                                style: TextStyle(color: AppColors.textSecondary, fontSize: 12),
                              ),
                            ],
                          ),
                        )
                      else
                        ListView.separated(
                          shrinkWrap: true,
                          physics: const NeverScrollableScrollPhysics(),
                          itemCount: summary.recentMeals.length,
                          separatorBuilder: (_, __) => const Divider(height: 12),
                          itemBuilder: (context, index) {
                            final meal = summary.recentMeals[index];
                            final timeFormatted = DateFormat('h:mm a').format(meal.mealTime);
                            return ListTile(
                              contentPadding: EdgeInsets.zero,
                              leading: Container(
                                width: 44,
                                height: 44,
                                decoration: BoxDecoration(
                                  color: AppColors.surfaceSubtle,
                                  borderRadius: BorderRadius.circular(10),
                                ),
                                child: Icon(
                                  _getMealIcon(meal.mealType),
                                  color: AppColors.primary,
                                ),
                              ),
                              title: Text(
                                meal.formattedMealType,
                                style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 14),
                              ),
                              subtitle: Text(
                                meal.foodNames.isNotEmpty
                                    ? meal.foodNames.join(', ')
                                    : '${meal.itemCount} items',
                                maxLines: 1,
                                overflow: TextOverflow.ellipsis,
                                style: const TextStyle(fontSize: 12),
                              ),
                              trailing: Text(
                                timeFormatted,
                                style: const TextStyle(color: AppColors.textSecondary, fontSize: 12),
                              ),
                            );
                          },
                        ),
                    ],
                  ),
                ),
              ),
              const SizedBox(height: 16),

              // Non-Diagnostic Medical Boundary Footnote
              Container(
                padding: const EdgeInsets.all(14),
                decoration: BoxDecoration(
                  color: AppColors.surface,
                  borderRadius: BorderRadius.circular(12),
                  border: Border.all(color: AppColors.borderDecorative),
                ),
                child: const Text(
                  AppConstants.medicalDisclaimer,
                  textAlign: TextAlign.center,
                  style: TextStyle(
                    fontSize: 11,
                    color: AppColors.textSecondary,
                    height: 1.4,
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildMealStatusCard(String title, IconData icon, MealStatusInfo? info) {
    final isLogged = info?.logged ?? false;

    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: isLogged ? AppColors.surfaceSubtle : AppColors.surface,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(
          color: isLogged ? AppColors.primaryLight : AppColors.borderDecorative,
          width: 1.2,
        ),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Icon(
                icon,
                size: 20,
                color: isLogged ? AppColors.primary : AppColors.textSecondary,
              ),
              Icon(
                isLogged ? Icons.check_circle : Icons.radio_button_unchecked,
                size: 16,
                color: isLogged ? AppColors.primary : AppColors.textSecondary,
              ),
            ],
          ),
          const SizedBox(height: 8),
          Text(
            title,
            style: TextStyle(
              fontSize: 13,
              fontWeight: FontWeight.bold,
              color: isLogged ? AppColors.primary : AppColors.textPrimary,
            ),
          ),
          const SizedBox(height: 2),
          Text(
            isLogged ? 'Logged' : 'Not logged',
            style: TextStyle(
              fontSize: 11,
              fontWeight: isLogged ? FontWeight.w600 : FontWeight.normal,
              color: isLogged ? AppColors.primaryLight : AppColors.textSecondary,
            ),
          ),
        ],
      ),
    );
  }

  int _countLoggedMeals(Map<String, MealStatusInfo> map) {
    return map.values.where((info) => info.logged).length;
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

