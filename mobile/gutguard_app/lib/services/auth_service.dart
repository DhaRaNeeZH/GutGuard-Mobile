import 'dart:convert';
import '../models/user.dart';
import 'api_client.dart';
import 'storage_service.dart';

/// GutGuard Mobile — Authentication Service.
///
/// Communicates with `/api/auth/*` endpoints and coordinates secure token persistence.

class AuthService {
  /// Register a new student account
  static Future<User> register({
    required String email,
    required String password,
    required String displayName,
    String? studentId,
  }) async {
    final response = await ApiClient.post(
      '/auth/register',
      body: {
        'email': email.trim(),
        'password': password,
        'display_name': displayName.trim(),
        if (studentId != null && studentId.trim().isNotEmpty)
          'student_id': studentId.trim(),
      },
      requireAuth: false,
    );

    final data = jsonDecode(response.body) as Map<String, dynamic>;
    if (response.statusCode == 201) {
      final tokensMap = data['tokens'] as Map<String, dynamic>?;
      final accessToken = (data['access_token'] ?? tokensMap?['access_token']) as String;
      final refreshToken = (data['refresh_token'] ?? tokensMap?['refresh_token']) as String;
      await StorageService.saveTokens(
        accessToken: accessToken,
        refreshToken: refreshToken,
      );
      return User.fromJson(data['user'] as Map<String, dynamic>);
    } else {
      final error = data['error'] ?? 'Registration failed';
      throw Exception(error.toString());
    }
  }

  /// Login with email and password
  static Future<User> login({
    required String email,
    required String password,
  }) async {
    final response = await ApiClient.post(
      '/auth/login',
      body: {
        'email': email.trim(),
        'password': password,
      },
      requireAuth: false,
    );

    final data = jsonDecode(response.body) as Map<String, dynamic>;
    if (response.statusCode == 200) {
      final tokensMap = data['tokens'] as Map<String, dynamic>?;
      final accessToken = (data['access_token'] ?? tokensMap?['access_token']) as String;
      final refreshToken = (data['refresh_token'] ?? tokensMap?['refresh_token']) as String;
      await StorageService.saveTokens(
        accessToken: accessToken,
        refreshToken: refreshToken,
      );
      return User.fromJson(data['user'] as Map<String, dynamic>);
    } else {
      final error = data['error'] ?? 'Invalid email or password';
      throw Exception(error.toString());
    }
  }

  /// Fetch authenticated student profile
  static Future<User> getProfile() async {
    final response = await ApiClient.get('/auth/profile', requireAuth: true);
    final data = jsonDecode(response.body) as Map<String, dynamic>;
    if (response.statusCode == 200) {
      return User.fromJson(data['user'] as Map<String, dynamic>);
    } else {
      throw Exception(data['error'] ?? 'Failed to load profile');
    }
  }

  /// Logout and revoke JWT tokens on the server via token_version increment
  static Future<void> logout() async {
    try {
      await ApiClient.post('/auth/logout', requireAuth: true);
    } catch (_) {
      // Ignore network errors on logout to allow local clear
    } finally {
      await StorageService.clearTokens();
    }
  }
}

