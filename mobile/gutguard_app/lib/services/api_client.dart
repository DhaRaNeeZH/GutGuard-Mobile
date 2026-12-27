import 'dart:convert';
import 'package:http/http.dart' as http;
import '../core/constants.dart';
import 'storage_service.dart';

/// GutGuard Mobile — Centralized REST API Client.
///
/// Wraps standard HTTP calls, attaches JWT Authorization Bearer headers,
/// and routes through the approved base URL (10.0.2.2 for emulator).

class ApiClient {
  static final http.Client _client = http.Client();

  /// Default headers for JSON REST API
  static Future<Map<String, String>> _getHeaders({bool requireAuth = true}) async {
    final headers = <String, String>{
      'Content-Type': 'application/json',
      'Accept': 'application/json',
    };

    if (requireAuth) {
      final token = await StorageService.getAccessToken();
      if (token != null && token.isNotEmpty) {
        headers['Authorization'] = 'Bearer $token';
      }
    }
    return headers;
  }

  /// Check backend health status (Used for Phase 1 verification)
  static Future<Map<String, dynamic>> checkHealth() async {
    final url = Uri.parse('${AppConstants.baseUrl}/health');
    final response = await _client.get(url, headers: {'Accept': 'application/json'});
    if (response.statusCode == 200) {
      return jsonDecode(response.body) as Map<String, dynamic>;
    } else {
      throw Exception('Server health check returned HTTP ${response.statusCode}');
    }
  }

  static Future<http.Response> get(String endpoint, {bool requireAuth = true}) async {
    final url = Uri.parse('${AppConstants.baseUrl}$endpoint');
    final headers = await _getHeaders(requireAuth: requireAuth);
    return await _client.get(url, headers: headers);
  }

  static Future<http.Response> post(
    String endpoint, {
    Map<String, dynamic>? body,
    bool requireAuth = true,
  }) async {
    final url = Uri.parse('${AppConstants.baseUrl}$endpoint');
    final headers = await _getHeaders(requireAuth: requireAuth);
    return await _client.post(
      url,
      headers: headers,
      body: body != null ? jsonEncode(body) : null,
    );
  }

  static Future<http.Response> put(
    String endpoint, {
    Map<String, dynamic>? body,
    bool requireAuth = true,
  }) async {
    final url = Uri.parse('${AppConstants.baseUrl}$endpoint');
    final headers = await _getHeaders(requireAuth: requireAuth);
    return await _client.put(
      url,
      headers: headers,
      body: body != null ? jsonEncode(body) : null,
    );
  }

  static Future<http.Response> delete(
    String endpoint, {
    bool requireAuth = true,
  }) async {
    final url = Uri.parse('${AppConstants.baseUrl}$endpoint');
    final headers = await _getHeaders(requireAuth: requireAuth);
    return await _client.delete(url, headers: headers);
  }
}
