import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:intl/intl.dart';
import '../../core/theme.dart';
import '../../core/weekly_summary_formatter.dart';
import '../../services/api_client.dart';
import '../../widgets/urgent_care_card.dart';

/// GutGuard Mobile — Insights & Reports Screen.
///
/// Rule-based habit insights derived from student's own logged data.
/// Covers GG-001 to GG-006 awareness rules. Non-diagnostic only.

class InsightsScreen extends StatefulWidget {
  const InsightsScreen({super.key});

  @override
  State<InsightsScreen> createState() => _InsightsScreenState();
}

class _InsightsScreenState extends State<InsightsScreen> {
  bool _isLoading = true;
  String? _errorMessage;

  // Raw data
  bool _showWeekly = true;
  Map<String, dynamic>? _dashboardData;
  Map<String, dynamic>? _weeklyData;
  List<Map<String, dynamic>> _recentMeals = [];
  double _waterTodayMl = 0;
  bool _stressLoggedToday = false;
  int _totalMealsLogged = 0;

  @override
  void initState() {
    super.initState();
    _loadInsightsData();
  }

  Future<void> _loadInsightsData() async {
    setState(() {
      _isLoading = true;
      _errorMessage = null;
    });
    try {
      final tzOffset = DateTime.now().timeZoneOffset.inMinutes;

      // Load dashboard summary, water summary, and weekly insights in parallel
      final dashRes = ApiClient.get('/dashboard/summary?tz_offset=$tzOffset');
      final waterRes = ApiClient.get('/water/today?tz_offset=$tzOffset');
      final weeklyRes = ApiClient.get('/insights/weekly?tz_offset=$tzOffset');

      final results = await Future.wait([dashRes, waterRes, weeklyRes]);
      if (!mounted) return;

      if (results[0].statusCode == 200) {
        final d = jsonDecode(results[0].body) as Map<String, dynamic>;
        setState(() {
          _dashboardData = d;
          _recentMeals = List<Map<String, dynamic>>.from(d['recent_meals'] ?? []);
          _totalMealsLogged = (d['total_meals_logged'] as num?)?.toInt() ?? 0;
          final habit = d['habit_snapshot'] as Map<String, dynamic>? ?? {};
          _stressLoggedToday = habit['stress_logged_today'] as bool? ?? false;
        });
      }

      if (results[1].statusCode == 200) {
        final w = jsonDecode(results[1].body) as Map<String, dynamic>;
        setState(() => _waterTodayMl = (w['total_ml'] as num?)?.toDouble() ?? 0);
      }

      if (results[2].statusCode == 200) {
        final wk = jsonDecode(results[2].body) as Map<String, dynamic>;
        setState(() => _weeklyData = wk);
      }
    } catch (e) {
      if (mounted) {
        setState(() => _errorMessage = 'Network error. Please ensure the backend is running.');
      }
    } finally {
      if (mounted) {
        setState(() => _isLoading = false);
      }
    }
  }

  // ── Insight Rule Generators ──────────────────────────────────────────────

  List<_InsightCard> _generateInsights() {
    final insights = <_InsightCard>[];
    final todayMeals = _dashboardData?['today_meals'] as Map<String, dynamic>? ?? {};

    final breakfastLogged = (todayMeals['breakfast'] as Map?)?['logged'] == true;
    final lunchLogged = (todayMeals['lunch'] as Map?)?['logged'] == true;
    final dinnerLogged = (todayMeals['dinner'] as Map?)?['logged'] == true;
    final snackLogged = (todayMeals['snack'] as Map?)?['logged'] == true;
    final mealsLoggedToday = [breakfastLogged, lunchLogged, dinnerLogged, snackLogged]
        .where((v) => v)
        .length;

    // GG-001: Breakfast Consistency
    insights.add(_InsightCard(
      ruleId: 'GG-001',
      title: 'Breakfast Habit',
      icon: Icons.wb_sunny_outlined,
      color: breakfastLogged ? AppColors.primary : AppColors.amberAlert,
      status: breakfastLogged ? _InsightStatus.positive : _InsightStatus.notice,
      message: breakfastLogged
          ? 'Great — breakfast logged today! Starting the day with a meal helps maintain stable energy during classes.'
          : 'Breakfast not yet logged today. Regular morning meals are associated with better focus during study sessions.',
    ));

    // GG-002: Meal Frequency Check
    final allFourLogged = mealsLoggedToday >= 4;
    insights.add(_InsightCard(
      ruleId: 'GG-002',
      title: 'Meal Frequency',
      icon: Icons.restaurant_menu_outlined,
      color: mealsLoggedToday >= 3 ? AppColors.primary : AppColors.amberAlert,
      status: mealsLoggedToday >= 3 ? _InsightStatus.positive : _InsightStatus.notice,
      message: allFourLogged
          ? 'All 4 meal slots logged today — excellent routine consistency!'
          : 'You\'ve logged $mealsLoggedToday / 4 meals today. Consistent meal timing supports digestive comfort during student life.',
    ));

    // GG-003: Water Tracking Awareness
    final waterPercent = (_waterTodayMl / 2500 * 100).clamp(0.0, 100.0).toInt();
    insights.add(_InsightCard(
      ruleId: 'GG-003',
      title: 'Hydration Awareness',
      icon: Icons.water_drop_outlined,
      color: _waterTodayMl >= 1500 ? AppColors.waterBlue : AppColors.amberAlert,
      status: _waterTodayMl >= 1500 ? _InsightStatus.positive : _InsightStatus.notice,
      message: _waterTodayMl == 0
          ? 'No water logged today yet. Regular fluid intake supports overall wellbeing during long study hours.'
          : 'You\'ve logged ${_waterTodayMl.toInt()} ml today ($waterPercent% of your 2500 ml reference). '
              '${_waterTodayMl >= 1500 ? "Good progress!" : "Consider logging more throughout the day."}',
    ));

    // GG-004: Stress Awareness
    insights.add(_InsightCard(
      ruleId: 'GG-004',
      title: 'Stress Awareness',
      icon: Icons.psychology_outlined,
      color: _stressLoggedToday ? AppColors.primary : AppColors.textSecondary,
      status: _stressLoggedToday ? _InsightStatus.positive : _InsightStatus.neutral,
      message: _stressLoggedToday
          ? 'Stress level logged today — self-awareness of academic stress is a positive habit.'
          : 'You haven\'t logged a stress entry today. Use the Stress Journal to track how academic pressure affects your routine.',
    ));

    // GG-005: Late Meal Pattern (checks recent meals logged at or after 21:00 / hour >= 21)
    bool hasLateMeal = false;
    for (final meal in _recentMeals) {
      final mealTimeStr = meal['meal_time'] as String?;
      if (mealTimeStr != null) {
        try {
          final mealTime = DateTime.parse(mealTimeStr).toLocal();
          if (mealTime.hour >= 21) {
            hasLateMeal = true;
            break;
          }
        } catch (_) {}
      }
    }
    if (hasLateMeal) {
      insights.add(const _InsightCard(
        ruleId: 'GG-005',
        title: 'Late Eating Pattern',
        icon: Icons.nightlight_outlined,
        color: AppColors.amberAlert,
        status: _InsightStatus.notice,
        message: 'A recent meal was logged after 9:00 PM. Eating very late in the evening can sometimes affect sleep quality and digestion. This is an awareness note, not a medical alert.',
      ));
    }

    // GG-006: Logging Streak Encouragement
    insights.add(_InsightCard(
      ruleId: 'GG-006',
      title: 'Your Logging Journey',
      icon: Icons.trending_up_outlined,
      color: AppColors.primary,
      status: _InsightStatus.info,
      message: _totalMealsLogged == 0
          ? 'Welcome to GutGuard! Start logging your meals to build your habit tracking history.'
          : 'You\'ve logged $_totalMealsLogged meal${_totalMealsLogged == 1 ? '' : 's'} in total since joining. Consistent logging helps you spot patterns in your routine over time.',
    ));

    return insights;
  }

  Future<void> _copyWeeklySummary() async {
    final data = _weeklyData;
    if (data == null) return;
    final text = WeeklySummaryFormatter.format(data);
    await Clipboard.setData(ClipboardData(text: text));
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      const SnackBar(
        content: Text('Weekly summary copied to clipboard'),
        behavior: SnackBarBehavior.floating,
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final insights = _isLoading ? <_InsightCard>[] : _generateInsights();
    final today = DateFormat('EEEE, d MMMM yyyy').format(DateTime.now());

    return Scaffold(
      appBar: AppBar(
        title: const Row(
          children: [
            Icon(Icons.bar_chart_outlined, color: AppColors.primary, size: 22),
            SizedBox(width: 10),
            Text('Insights'),
          ],
        ),
        actions: [
          if (_weeklyData != null)
            IconButton(
              icon: const Icon(Icons.copy_all_outlined),
              tooltip: 'Copy weekly summary',
              onPressed: _copyWeeklySummary,
            ),
          IconButton(
            icon: const Icon(Icons.refresh_outlined),
            onPressed: _loadInsightsData,
          ),
        ],
      ),
      body: _isLoading
          ? const Center(child: CircularProgressIndicator())
          : RefreshIndicator(
              onRefresh: _loadInsightsData,
              child: SingleChildScrollView(
                physics: const AlwaysScrollableScrollPhysics(),
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    // Header
                    Container(
                      padding: const EdgeInsets.all(16),
                      decoration: BoxDecoration(
                        color: AppColors.surfaceSubtle,
                        borderRadius: BorderRadius.circular(14),
                        border: Border.all(color: AppColors.primaryLight.withOpacity(0.3)),
                      ),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(today, style: const TextStyle(fontSize: 12, color: AppColors.textSecondary)),
                          const SizedBox(height: 4),
                          const Text(
                            'Your Habit Insights',
                            style: TextStyle(fontSize: 20, fontWeight: FontWeight.bold, color: AppColors.primary),
                          ),
                          const SizedBox(height: 4),
                          const Text(
                            'Based on your personal logged data — not medical advice.',
                            style: TextStyle(fontSize: 12, color: AppColors.textSecondary),
                          ),
                        ],
                      ),
                    ),
                    const SizedBox(height: 16),

                    if (_errorMessage != null)
                      Container(
                        padding: const EdgeInsets.all(12),
                        margin: const EdgeInsets.only(bottom: 12),
                        decoration: BoxDecoration(
                          color: AppColors.coralNotice.withValues(alpha: 0.1),
                          borderRadius: BorderRadius.circular(8),
                          border: Border.all(color: AppColors.coralNotice.withValues(alpha: 0.3)),
                        ),
                        child: Text(_errorMessage!, style: const TextStyle(color: AppColors.coralNotice, fontSize: 13)),
                      ),

                    SegmentedButton<bool>(
                      segments: const [
                        ButtonSegment<bool>(
                          value: true,
                          label: Text('Last 7 Days'),
                          icon: Icon(Icons.date_range_outlined),
                        ),
                        ButtonSegment<bool>(
                          value: false,
                          label: Text('Today'),
                          icon: Icon(Icons.today_outlined),
                        ),
                      ],
                      selected: {_showWeekly},
                      onSelectionChanged: (selection) {
                        setState(() => _showWeekly = selection.first);
                      },
                    ),
                    const SizedBox(height: 16),

                    if (_showWeekly)
                      ..._buildWeeklyWidgets(context)
                    else ...[
                      // Today's summary stats
                      Row(
                        children: [
                          _buildStatChip(Icons.restaurant_outlined, '${_dashboardData != null ? _countTodayMeals() : 0}/4', 'Meals', AppColors.primary),
                          const SizedBox(width: 10),
                          _buildStatChip(Icons.water_drop_outlined, '${_waterTodayMl.toInt()} ml', 'Water', AppColors.waterBlue),
                          const SizedBox(width: 10),
                          _buildStatChip(Icons.psychology_outlined, _stressLoggedToday ? 'Logged' : 'None', 'Stress', AppColors.amberAlert),
                        ],
                      ),
                      const SizedBox(height: 20),

                      // Insight cards
                      ...insights.map((insight) => Padding(
                            padding: const EdgeInsets.only(bottom: 12),
                            child: _buildInsightCard(context, insight),
                          )),
                    ],

                    const SizedBox(height: 8),
                    Container(
                      padding: const EdgeInsets.all(14),
                      decoration: BoxDecoration(
                        color: AppColors.surface,
                        borderRadius: BorderRadius.circular(12),
                        border: Border.all(color: AppColors.borderDecorative),
                      ),
                      child: const Text(
                        '⚕️ These insights are based solely on your personal self-reported data. They are awareness observations — not medical advice, diagnoses, or treatment recommendations. For health concerns, consult a qualified healthcare professional.',
                        style: TextStyle(fontSize: 11, color: AppColors.textSecondary, height: 1.4),
                        textAlign: TextAlign.center,
                      ),
                    ),
                  ],
                ),
              ),
            ),
    );
  }

  int _countTodayMeals() {
    final todayMeals = _dashboardData?['today_meals'] as Map<String, dynamic>? ?? {};
    return todayMeals.values
        .where((v) => v is Map && v['logged'] == true)
        .length;
  }

  List<Widget> _buildWeeklyWidgets(BuildContext context) {
    final data = _weeklyData;
    if (data == null) {
      return [
        Container(
          padding: const EdgeInsets.all(16),
          decoration: BoxDecoration(
            color: AppColors.surface,
            borderRadius: BorderRadius.circular(12),
            border: Border.all(color: AppColors.borderDecorative),
          ),
          child: const Text(
            'Weekly summary is unavailable right now. Pull down to refresh.',
            style: TextStyle(color: AppColors.textSecondary, fontSize: 13),
            textAlign: TextAlign.center,
          ),
        ),
      ];
    }

    final meals = data['meals'] as Map<String, dynamic>? ?? {};
    final water = data['water'] as Map<String, dynamic>? ?? {};
    final stress = data['stress'] as Map<String, dynamic>? ?? {};
    final symptoms = data['symptoms'] as Map<String, dynamic>? ?? {};
    final nutrients = data['nutrients'] as Map<String, dynamic>?;
    final nudge = data['doctor_nudge'] as Map<String, dynamic>? ?? {};
    final observations = List<Map<String, dynamic>>.from(data['observations'] ?? []);
    final patterns = List<Map<String, dynamic>>.from(data['patterns'] ?? []);

    final widgets = <Widget>[];

    if (nudge['show'] == true && (nudge['reason'] as String?)?.isNotEmpty == true) {
      widgets.add(
        Container(
          padding: const EdgeInsets.all(14),
          margin: const EdgeInsets.only(bottom: 12),
          decoration: BoxDecoration(
            color: AppColors.coralNotice.withValues(alpha: 0.08),
            borderRadius: BorderRadius.circular(14),
            border: Border.all(color: AppColors.coralNotice.withValues(alpha: 0.35), width: 1.2),
          ),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Icon(Icons.medical_information_outlined, color: AppColors.coralNotice, size: 22),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Text(
                      'Consider a Check-In',
                      style: TextStyle(fontWeight: FontWeight.bold, fontSize: 14, color: AppColors.coralNotice),
                    ),
                    const SizedBox(height: 4),
                    Text(
                      nudge['reason'] as String,
                      style: const TextStyle(fontSize: 13, color: AppColors.textPrimary, height: 1.4),
                    ),
                  ],
                ),
              ),
            ],
          ),
        ),
      );
    }

    widgets.add(
      const Padding(
        padding: EdgeInsets.only(bottom: 16),
        child: UrgentCareCard(collapsible: true),
      ),
    );

    final waterDays = (water['days_logged'] as num?)?.toInt() ?? 0;
    final avgWaterMl = (water['avg_ml_on_logged_days'] as num?)?.round() ?? 0;
    final stressEntries = (stress['entries'] as num?)?.toInt() ?? 0;
    final avgStress = (stress['avg_level'] as num?)?.toStringAsFixed(1) ?? '0.0';
    final symptomDays = (symptoms['days_with_symptoms'] as num?)?.toInt() ?? 0;

    final waterLabel = waterDays >= 3
        ? 'Avg Water'
        : 'Water ($waterDays ${waterDays == 1 ? 'day' : 'days'})';
    final stressLabel = stressEntries >= 3
        ? 'Avg Stress'
        : 'Stress ($stressEntries ${stressEntries == 1 ? 'entry' : 'entries'})';

    widgets.addAll([
      Row(
        children: [
          _buildStatChip(Icons.water_drop_outlined, '$avgWaterMl ml', waterLabel, AppColors.waterBlue),
          const SizedBox(width: 10),
          _buildStatChip(Icons.psychology_outlined, '$avgStress / 5', stressLabel, AppColors.amberAlert),
          const SizedBox(width: 10),
          _buildStatChip(Icons.healing_outlined, '$symptomDays / 7 d', 'Symptoms', AppColors.coralNotice),
        ],
      ),
      const SizedBox(height: 16),
      _buildWeeklyMealsCard(meals),
      const SizedBox(height: 16),
      _buildNutrientVarietyCard(nutrients),
      const SizedBox(height: 16),
    ]);

    for (final obs in observations) {
      final level = (obs['level'] as String?) ?? 'info';
      final status = switch (level) {
        'positive' => _InsightStatus.positive,
        'notice' => _InsightStatus.notice,
        'neutral' => _InsightStatus.neutral,
        _ => _InsightStatus.info,
      };
      final color = switch (status) {
        _InsightStatus.positive => AppColors.primary,
        _InsightStatus.notice => AppColors.amberAlert,
        _InsightStatus.neutral => AppColors.textSecondary,
        _InsightStatus.info => AppColors.waterBlue,
      };
      widgets.add(
        Padding(
          padding: const EdgeInsets.only(bottom: 12),
          child: _buildInsightCard(
            context,
            _InsightCard(
              ruleId: (obs['id'] as String?) ?? 'WK',
              title: 'Weekly Observation',
              icon: Icons.insights_outlined,
              color: color,
              status: status,
              message: (obs['text'] as String?) ?? '',
            ),
          ),
        ),
      );
    }

    if (patterns.isNotEmpty) {
      widgets.add(const SizedBox(height: 4));
      widgets.add(_buildPatternsCard(patterns));
      widgets.add(const SizedBox(height: 12));
    }

    return widgets;
  }

  Widget _buildNutrientVarietyCard(Map<String, dynamic>? nutrients) {
    const rows = [
      ('protein', 'Protein'),
      ('calcium', 'Calcium'),
      ('iron', 'Iron'),
      ('fibre', 'Fibre'),
      ('vitamin_c', 'Vitamin C'),
    ];
    final daysWithMeals = (nutrients?['days_with_meals'] as num?)?.toInt() ?? 0;
    final byNutrient = nutrients?['by_nutrient'] as Map<String, dynamic>? ?? {};
    final notEnoughData = nutrients == null || daysWithMeals < 3;

    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              'Nutrient Variety This Week',
              style: TextStyle(fontSize: 15, fontWeight: FontWeight.bold, color: AppColors.primary),
            ),
            const SizedBox(height: 12),
            if (notEnoughData)
              const Padding(
                padding: EdgeInsets.symmetric(vertical: 8),
                child: Text(
                  'Not enough data yet',
                  style: TextStyle(fontSize: 13, color: AppColors.textSecondary),
                ),
              )
            else
              ...rows.map((entry) {
                final info = byNutrient[entry.$1] as Map<String, dynamic>? ?? {};
                final daysWith = (info['days_with'] as num?)?.toInt() ?? 0;
                final progress = daysWithMeals > 0
                    ? (daysWith / daysWithMeals).clamp(0.0, 1.0)
                    : 0.0;
                return Padding(
                  padding: const EdgeInsets.only(bottom: 12),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        mainAxisAlignment: MainAxisAlignment.spaceBetween,
                        children: [
                          Text(
                            entry.$2,
                            style: const TextStyle(
                              fontSize: 13,
                              fontWeight: FontWeight.w600,
                              color: AppColors.textPrimary,
                            ),
                          ),
                          Text(
                            'logged on $daysWith of $daysWithMeals days',
                            style: const TextStyle(
                              fontSize: 12,
                              color: AppColors.textSecondary,
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: 6),
                      ClipRRect(
                        borderRadius: BorderRadius.circular(6),
                        child: LinearProgressIndicator(
                          value: progress,
                          minHeight: 7,
                          backgroundColor: AppColors.surfaceSubtle,
                          valueColor: AlwaysStoppedAnimation<Color>(
                            AppColors.primary.withValues(alpha: 0.65),
                          ),
                        ),
                      ),
                    ],
                  ),
                );
              }),
            const Divider(height: 16),
            const Text(
              'Based on the foods you logged. This is approximate and is not a nutrition assessment.',
              style: TextStyle(
                fontSize: 11,
                color: AppColors.textSecondary,
                height: 1.4,
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildWeeklyMealsCard(Map<String, dynamic> meals) {
    const slots = [
      ('breakfast', 'Breakfast', Icons.wb_sunny_outlined),
      ('lunch', 'Lunch', Icons.lunch_dining_outlined),
      ('dinner', 'Dinner', Icons.nightlight_round_outlined),
      ('snack', 'Snacks', Icons.cookie_outlined),
    ];
    final lateCount = (meals['late_meals_count'] as num?)?.toInt() ?? 0;

    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              '7-Day Meal Routine',
              style: TextStyle(fontSize: 15, fontWeight: FontWeight.bold, color: AppColors.primary),
            ),
            const SizedBox(height: 12),
            ...slots.map((slot) {
              final info = meals[slot.$1] as Map<String, dynamic>? ?? {};
              final days = (info['days_logged'] as num?)?.toInt() ?? 0;
              final typical = info['typical_time'] as String?;
              return Padding(
                padding: const EdgeInsets.only(bottom: 8),
                child: Row(
                  children: [
                    Icon(slot.$3, size: 18, color: AppColors.primary),
                    const SizedBox(width: 10),
                    Expanded(
                      child: Text(slot.$2, style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w600)),
                    ),
                    Text(
                      '$days / 7 days',
                      style: const TextStyle(fontSize: 12, color: AppColors.textPrimary, fontWeight: FontWeight.w500),
                    ),
                    const SizedBox(width: 12),
                    Text(
                      typical != null ? 'Typical: $typical' : 'Not logged',
                      style: const TextStyle(fontSize: 12, color: AppColors.textSecondary),
                    ),
                  ],
                ),
              );
            }),
            const Divider(height: 16),
            Text(
              'Meals at or after 9:00 PM: $lateCount',
              style: TextStyle(
                fontSize: 12,
                fontWeight: FontWeight.w600,
                color: lateCount > 0 ? AppColors.amberAlert : AppColors.textSecondary,
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildPatternsCard(List<Map<String, dynamic>> patterns) {
    const factorLabels = {
      'late_meal': 'Late meal (9 PM+)',
      'high_stress': 'High stress (4+)',
      'water_below_1500': 'Water < 1500 ml',
      'breakfast_not_logged': 'Breakfast not logged',
    };

    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              'Same-Day Factors on Symptom Days',
              style: TextStyle(fontSize: 15, fontWeight: FontWeight.bold, color: AppColors.primary),
            ),
            const SizedBox(height: 4),
            const Text(
              'Co-occurring habits also logged on the same day — for awareness only.',
              style: TextStyle(fontSize: 11, color: AppColors.textSecondary),
            ),
            const SizedBox(height: 12),
            ...patterns.map((p) {
              final dateStr = (p['date'] as String?) ?? '';
              final symptomList = List<String>.from(p['symptoms'] ?? []);
              final factors = List<String>.from(p['same_day_factors'] ?? []);
              return Padding(
                padding: const EdgeInsets.only(bottom: 12),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      '$dateStr • ${symptomList.map((s) => s.replaceAll('_', ' ')).join(', ')}',
                      style: const TextStyle(fontSize: 13, fontWeight: FontWeight.bold, color: AppColors.textPrimary),
                    ),
                    const SizedBox(height: 6),
                    if (factors.isEmpty)
                      const Text(
                        'No flagged factors also logged on this day.',
                        style: TextStyle(fontSize: 12, color: AppColors.textSecondary),
                      )
                    else
                      Wrap(
                        spacing: 6,
                        runSpacing: 6,
                        children: factors
                            .map((f) => Chip(
                                  label: Text(factorLabels[f] ?? f, style: const TextStyle(fontSize: 11)),
                                  visualDensity: VisualDensity.compact,
                                  backgroundColor: AppColors.amberAlert.withValues(alpha: 0.1),
                                  side: BorderSide(color: AppColors.amberAlert.withValues(alpha: 0.3)),
                                ))
                            .toList(),
                      ),
                  ],
                ),
              );
            }),
          ],
        ),
      ),
    );
  }

  Widget _buildStatChip(IconData icon, String value, String label, Color color) {
    return Expanded(
      child: Container(
        padding: const EdgeInsets.symmetric(vertical: 12),
        decoration: BoxDecoration(
          color: color.withOpacity(0.08),
          borderRadius: BorderRadius.circular(12),
          border: Border.all(color: color.withOpacity(0.25)),
        ),
        child: Column(
          children: [
            Icon(icon, color: color, size: 20),
            const SizedBox(height: 4),
            Text(value, style: TextStyle(fontSize: 14, fontWeight: FontWeight.bold, color: color)),
            Text(label, style: const TextStyle(fontSize: 11, color: AppColors.textSecondary)),
          ],
        ),
      ),
    );
  }

  Widget _buildInsightCard(BuildContext context, _InsightCard insight) {
    Color bgColor;
    Color borderColor;
    switch (insight.status) {
      case _InsightStatus.positive:
        bgColor = AppColors.surfaceSubtle;
        borderColor = AppColors.primaryLight.withOpacity(0.4);
        break;
      case _InsightStatus.notice:
        bgColor = AppColors.amberAlert.withOpacity(0.06);
        borderColor = AppColors.amberAlert.withOpacity(0.3);
        break;
      case _InsightStatus.neutral:
        bgColor = AppColors.surface;
        borderColor = AppColors.borderDecorative;
        break;
      case _InsightStatus.info:
        bgColor = AppColors.waterBlue.withOpacity(0.06);
        borderColor = AppColors.waterBlue.withOpacity(0.25);
    }

    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: bgColor,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: borderColor, width: 1.2),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Container(
            width: 40,
            height: 40,
            decoration: BoxDecoration(
              color: insight.color.withOpacity(0.12),
              borderRadius: BorderRadius.circular(10),
            ),
            child: Icon(insight.icon, color: insight.color, size: 22),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    Text(
                      insight.title,
                      style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 14),
                    ),
                    const SizedBox(width: 6),
                    Text(
                      insight.ruleId,
                      style: const TextStyle(fontSize: 10, color: AppColors.textSecondary, fontWeight: FontWeight.w500),
                    ),
                  ],
                ),
                const SizedBox(height: 4),
                Text(
                  insight.message,
                  style: const TextStyle(fontSize: 13, color: AppColors.textPrimary, height: 1.4),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

enum _InsightStatus { positive, notice, neutral, info }

class _InsightCard {
  final String ruleId;
  final String title;
  final IconData icon;
  final Color color;
  final _InsightStatus status;
  final String message;

  const _InsightCard({
    required this.ruleId,
    required this.title,
    required this.icon,
    required this.color,
    required this.status,
    required this.message,
  });
}

