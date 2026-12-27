import 'package:flutter/material.dart';
import '../core/theme.dart';

/// Display label helper for approximate nutrient-group tags.
String formatNutrientTagLabel(String tag) {
  switch (tag.trim().toLowerCase()) {
    case 'protein':
      return 'Protein';
    case 'calcium':
      return 'Calcium';
    case 'iron':
      return 'Iron';
    case 'fibre':
      return 'Fibre';
    case 'vitamin_c':
      return 'Vitamin C';
    default:
      return tag;
  }
}

/// Calm, neutral chip row for food nutrient-group tags.
class NutrientTagChips extends StatelessWidget {
  final List<String> tags;

  const NutrientTagChips({super.key, required this.tags});

  @override
  Widget build(BuildContext context) {
    if (tags.isEmpty) return const SizedBox.shrink();
    return Padding(
      padding: const EdgeInsets.only(top: 4),
      child: Wrap(
        spacing: 6,
        runSpacing: 4,
        children: tags.map((tag) {
          return Container(
            padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2),
            decoration: BoxDecoration(
              color: AppColors.surfaceSubtle,
              borderRadius: BorderRadius.circular(10),
              border: Border.all(color: AppColors.borderDecorative),
            ),
            child: Text(
              formatNutrientTagLabel(tag),
              style: const TextStyle(
                fontSize: 10,
                color: AppColors.textSecondary,
                fontWeight: FontWeight.w600,
              ),
            ),
          );
        }).toList(),
      ),
    );
  }
}
