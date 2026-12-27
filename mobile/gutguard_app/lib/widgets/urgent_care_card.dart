import 'package:flutter/material.dart';
import '../core/theme.dart';

/// Calm, static urgent-care awareness card shared between Symptoms and Insights.
class UrgentCareCard extends StatelessWidget {
  final bool collapsible;

  const UrgentCareCard({super.key, this.collapsible = false});

  static const String titleText = 'When to seek urgent medical care';
  static const String bodyText =
      'Get help straight away if you notice: vomiting blood or material that looks '
      'like coffee grounds, black sticky stools, sudden severe stomach pain, or '
      'fainting or severe weakness. GutGuard cannot tell whether you have an '
      'ulcer or any other condition. Many people with stomach problems have no '
      'symptoms, so if discomfort keeps coming back, please see a doctor.';

  @override
  Widget build(BuildContext context) {
    final decoration = BoxDecoration(
      color: AppColors.amberAlert.withValues(alpha: 0.06),
      borderRadius: BorderRadius.circular(14),
      border: Border.all(
        color: AppColors.amberAlert.withValues(alpha: 0.28),
        width: 1.2,
      ),
    );

    if (collapsible) {
      return Container(
        decoration: decoration,
        child: Theme(
          data: Theme.of(context).copyWith(dividerColor: Colors.transparent),
          child: const ExpansionTile(
            initiallyExpanded: false,
            tilePadding: EdgeInsets.symmetric(horizontal: 14, vertical: 2),
            childrenPadding: EdgeInsets.fromLTRB(14, 0, 14, 14),
            leading: Icon(Icons.info_outline, color: AppColors.amberAlert, size: 20),
            title: Text(
              titleText,
              style: TextStyle(
                fontWeight: FontWeight.w600,
                fontSize: 13,
                color: AppColors.textPrimary,
              ),
            ),
            children: [
              Text(
                bodyText,
                style: TextStyle(
                  fontSize: 12.5,
                  color: AppColors.textPrimary,
                  height: 1.45,
                ),
              ),
            ],
          ),
        ),
      );
    }

    return Container(
      padding: const EdgeInsets.all(14),
      decoration: decoration,
      child: const Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(Icons.info_outline, color: AppColors.amberAlert, size: 20),
          SizedBox(width: 10),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  titleText,
                  style: TextStyle(
                    fontWeight: FontWeight.bold,
                    fontSize: 13.5,
                    color: AppColors.textPrimary,
                  ),
                ),
                SizedBox(height: 6),
                Text(
                  bodyText,
                  style: TextStyle(
                    fontSize: 12.5,
                    color: AppColors.textPrimary,
                    height: 1.45,
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
