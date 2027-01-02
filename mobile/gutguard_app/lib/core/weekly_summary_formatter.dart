/// Formats a plain-text, non-diagnostic 7-day habit summary for copying/sharing.
class WeeklySummaryFormatter {
  static const List<MapEntry<String, String>> _nutrientLabels = [
    MapEntry('protein', 'Protein'),
    MapEntry('calcium', 'Calcium'),
    MapEntry('iron', 'Iron'),
    MapEntry('fibre', 'Fibre'),
    MapEntry('vitamin_c', 'Vitamin C'),
  ];

  static String format(Map<String, dynamic> data, {DateTime? generatedAt}) {
    final now = generatedAt ?? DateTime.now();
    final dateStr =
        '${now.year.toString().padLeft(4, '0')}-${now.month.toString().padLeft(2, '0')}-${now.day.toString().padLeft(2, '0')}';

    final meals = data['meals'] as Map<String, dynamic>? ?? {};
    final water = data['water'] as Map<String, dynamic>? ?? {};
    final stress = data['stress'] as Map<String, dynamic>? ?? {};
    final symptoms = data['symptoms'] as Map<String, dynamic>? ?? {};
    final nutrients = data['nutrients'] as Map<String, dynamic>?;
    final observations =
        List<Map<String, dynamic>>.from(data['observations'] ?? []);

    final lateCount = (meals['late_meals_count'] as num?)?.toInt() ?? 0;
    final waterDays = (water['days_logged'] as num?)?.toInt() ?? 0;
    final avgWaterMl = (water['avg_ml_on_logged_days'] as num?)?.round() ?? 0;
    final stressEntries = (stress['entries'] as num?)?.toInt() ?? 0;
    final avgStress =
        (stress['avg_level'] as num?)?.toStringAsFixed(1) ?? '0.0';
    final symptomDays = (symptoms['days_with_symptoms'] as num?)?.toInt() ?? 0;

    final buf = StringBuffer()
      ..writeln('GutGuard Weekly Habit Summary')
      ..writeln('Generated: $dateStr')
      ..writeln()
      ..writeln('Weekly Overview (last 7 days)')
      ..writeln('- Late meals (after 9 PM): $lateCount')
      ..writeln(
        waterDays > 0
            ? '- Water logged: $waterDays/7 days (avg $avgWaterMl ml on logged days)'
            : '- Water logged: 0/7 days (not logged)',
      )
      ..writeln(
        stressEntries > 0
            ? '- Stress entries: $stressEntries (avg $avgStress/5)'
            : '- Stress entries: 0 (not logged)',
      )
      ..writeln('- Days with symptom logs: $symptomDays/7');

    if (nutrients != null) {
      final daysWithMeals =
          (nutrients['days_with_meals'] as num?)?.toInt() ?? 0;
      final rawByNutrient = nutrients['by_nutrient'];
      final byNutrient = rawByNutrient is Map
          ? Map<String, dynamic>.from(rawByNutrient)
          : <String, dynamic>{};
      buf
        ..writeln()
        ..writeln('Nutrient Variety This Week');
      if (daysWithMeals < 3) {
        buf.writeln(
          '- Not enough data yet (logged meals on $daysWithMeals of 7 days).',
        );
      } else {
        for (final entry in _nutrientLabels) {
          final info = byNutrient[entry.key] as Map<String, dynamic>? ?? {};
          final daysWith = (info['days_with'] as num?)?.toInt() ?? 0;
          final label = (info['label'] as String?) ?? 'not_enough_data';
          buf.writeln(
            '- ${entry.value}: logged on $daysWith of $daysWithMeals days ($label)',
          );
        }
      }
    }

    if (observations.isNotEmpty) {
      buf
        ..writeln()
        ..writeln('Observations');
      for (final obs in observations) {
        final text = (obs['text'] as String?)?.trim() ?? '';
        if (text.isNotEmpty) {
          buf.writeln('- $text');
        }
      }
    }

    buf
      ..writeln()
      ..writeln(
        'Note: Based on self-reported logs. This summary is approximate and is not medical advice or a nutrition assessment.',
      );

    return buf.toString().trim();
  }
}
