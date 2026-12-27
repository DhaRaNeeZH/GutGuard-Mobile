import 'dart:convert';
import '../models/dashboard_summary.dart';
import 'api_client.dart';

/// GutGuard Mobile — Dashboard Service.
///
/// Fetches real-time student routine summaries, today's meal status,
/// and recent eating logs.

class DashboardService {
  static Future<DashboardSummary> getSummary({String? date}) async {
    final endpoint = date != null ? '/dashboard/summary?date=$date' : '/dashboard/summary';
    final response = await ApiClient.get(endpoint, requireAuth: true);

    if (response.statusCode == 200) {
      final data = jsonDecode(response.body) as Map<String, dynamic>;
      return DashboardSummary.fromJson(data);
    } else {
      final data = jsonDecode(response.body) as Map<String, dynamic>?;
      throw Exception(data?['error'] ?? 'Failed to load dashboard summary');
    }
  }
}

