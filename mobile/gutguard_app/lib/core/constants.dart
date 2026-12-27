/// GutGuard Mobile — Application Constants.
///
/// Centralizes configuration, Android networking base URLs,
/// and pervasive non-diagnostic medical disclaimers.

class AppConstants {
  static const String appName = 'GutGuard';
  static const String appTagline = 'A Smart Routine & Habit Companion for Students';
  static const String appVersion = '1.0.0';

  // ── Network Configuration ──────────────────────────────────────────────────
  /// Set [useEmulator] to true when testing inside Android Virtual Device (AVD).
  /// In the emulator, 10.0.2.2 routes directly to your development PC's localhost.
  /// Set to false and adjust [pcLanIp] when testing on a physical phone over Wi-Fi.
  static const bool useEmulator = true;
  static const String pcLanIp = '10.23.6.30'; // Development host Wi-Fi IPv4 address
  static const int apiPort = 5000;

  static String get baseUrl {
    if (useEmulator) {
      return 'http://10.0.2.2:$apiPort/api';
    } else {
      return 'http://$pcLanIp:$apiPort/api';
    }
  }

  // ── Medical Boundaries & Ethical Disclaimer ────────────────────────────────
  static const String medicalDisclaimer =
      'IMPORTANT NOTICE: GutGuard is a supportive habit-monitoring and lifestyle-awareness '
      'tool. It is NOT a medical device, diagnostic system, or clinical treatment tool. '
      'It does not diagnose peptic ulcers, predict ulcer probability, or prescribe treatments. '
      'All records reflect self-reported entries. If you experience persistent or worsening '
      'symptoms, consult a qualified healthcare professional.';

  // ── Demonstration Defaults ─────────────────────────────────────────────────
  /// Illustrative, non-medical default for student hydration tracking (configurable by user).
  static const double defaultDemoWaterTargetMl = 2500.0;
}
