import 'package:flutter_test/flutter_test.dart';
import 'package:gutguard_app/core/weekly_summary_formatter.dart';

void main() {
  test('formats full weekly summary with nutrient variety and disclaimer', () {
    final text = WeeklySummaryFormatter.format(
      {
        'meals': {'late_meals_count': 2},
        'water': {'days_logged': 5, 'avg_ml_on_logged_days': 1850.4},
        'stress': {'entries': 3, 'avg_level': 2.66},
        'symptoms': {'days_with_symptoms': 1},
        'nutrients': {
          'days_with_meals': 6,
          'by_nutrient': {
            'protein': {'days_with': 4, 'label': 'sometimes'},
            'calcium': {'days_with': 1, 'label': 'rarely'},
            'iron': {'days_with': 2, 'label': 'sometimes'},
            'fibre': {'days_with': 5, 'label': 'often'},
            'vitamin_c': {'days_with': 0, 'label': 'rarely'},
          },
        },
        'observations': [
          {'text': 'Protein-rich foods were logged on 4 of 6 days.'},
        ],
      },
      generatedAt: DateTime(2027, 1, 2),
    );

    expect(text, contains('Generated: 2027-01-02'));
    expect(text, contains('Water logged: 5/7 days (avg 1850 ml on logged days)'));
    expect(text, contains('Protein: logged on 4 of 6 days (sometimes)'));
    expect(text, contains('Fibre: logged on 5 of 6 days (often)'));
    expect(text, contains('not medical advice or a nutrition assessment'));

    final lower = text.toLowerCase();
    for (final forbidden in [
      'deficient',
      'lack',
      'should',
      'need more',
      'cause',
      'skipped',
    ]) {
      expect(lower, isNot(contains(forbidden)));
    }
  });

  test('handles empty week and insufficient nutrient data gracefully', () {
    final text = WeeklySummaryFormatter.format(
      {
        'meals': {'late_meals_count': 0},
        'water': {'days_logged': 0, 'avg_ml_on_logged_days': 0},
        'stress': {'entries': 0, 'avg_level': 0},
        'symptoms': {'days_with_symptoms': 0},
        'nutrients': {'days_with_meals': 1, 'by_nutrient': {}},
      },
      generatedAt: DateTime(2027, 1, 2),
    );

    expect(text, contains('Water logged: 0/7 days (not logged)'));
    expect(text, contains('Stress entries: 0 (not logged)'));
    expect(text, contains('Not enough data yet'));
  });
}
