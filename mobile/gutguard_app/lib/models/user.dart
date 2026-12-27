/// GutGuard Mobile — User Model.
///
/// Represents an authenticated student or staff user.

class User {
  final int id;
  final String email;
  final String displayName;
  final String? studentId;
  final String role;
  final int tokenVersion;

  const User({
    required this.id,
    required this.email,
    required this.displayName,
    this.studentId,
    required this.role,
    this.tokenVersion = 1,
  });

  factory User.fromJson(Map<String, dynamic> json) {
    return User(
      id: json['id'] as int,
      email: json['email'] as String? ?? '',
      displayName: json['display_name'] as String? ?? '',
      studentId: json['student_id'] as String?,
      role: json['role'] as String? ?? 'student',
      tokenVersion: json['token_version'] as int? ?? 1,
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'email': email,
      'display_name': displayName,
      'student_id': studentId,
      'role': role,
      'token_version': tokenVersion,
    };
  }
}

