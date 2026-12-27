import 'package:flutter/foundation.dart';
import 'package:flutter_local_notifications/flutter_local_notifications.dart';
import 'package:shared_preferences/shared_preferences.dart';
// ignore: depend_on_referenced_packages
import 'package:timezone/data/latest_all.dart' as tz_data;
// ignore: depend_on_referenced_packages
import 'package:timezone/timezone.dart' as tz;

/// Abstraction over notification plugin calls so unit tests can verify
/// initialization, scheduling, cancellation, payloads, and permissions.
abstract class NotificationGateway {
  Future<bool?> initialize(
    InitializationSettings settings, {
    DidReceiveNotificationResponseCallback? onDidReceiveNotificationResponse,
  });

  Future<NotificationAppLaunchDetails?> getNotificationAppLaunchDetails();

  Future<bool?> areNotificationsEnabled();

  Future<bool?> requestNotificationsPermission();

  Future<void> zonedSchedule(
    int id,
    String? title,
    String? body,
    tz.TZDateTime scheduledDate,
    NotificationDetails notificationDetails, {
    required UILocalNotificationDateInterpretation
        uiLocalNotificationDateInterpretation,
    AndroidScheduleMode? androidScheduleMode,
    String? payload,
    DateTimeComponents? matchDateTimeComponents,
  });

  Future<void> cancel(int id);
}

class _PluginNotificationGateway implements NotificationGateway {
  final FlutterLocalNotificationsPlugin _plugin;

  _PluginNotificationGateway([FlutterLocalNotificationsPlugin? plugin])
      : _plugin = plugin ?? FlutterLocalNotificationsPlugin();

  @override
  Future<bool?> initialize(
    InitializationSettings settings, {
    DidReceiveNotificationResponseCallback? onDidReceiveNotificationResponse,
  }) {
    return _plugin.initialize(
      settings,
      onDidReceiveNotificationResponse: onDidReceiveNotificationResponse,
    );
  }

  @override
  Future<NotificationAppLaunchDetails?> getNotificationAppLaunchDetails() {
    return _plugin.getNotificationAppLaunchDetails();
  }

  @override
  Future<bool?> areNotificationsEnabled() async {
    final android = _plugin.resolvePlatformSpecificImplementation<
        AndroidFlutterLocalNotificationsPlugin>();
    if (android == null) return true;
    return android.areNotificationsEnabled();
  }

  @override
  Future<bool?> requestNotificationsPermission() async {
    final android = _plugin.resolvePlatformSpecificImplementation<
        AndroidFlutterLocalNotificationsPlugin>();
    if (android == null) return true;
    return android.requestNotificationsPermission();
  }

  @override
  Future<void> zonedSchedule(
    int id,
    String? title,
    String? body,
    tz.TZDateTime scheduledDate,
    NotificationDetails notificationDetails, {
    required UILocalNotificationDateInterpretation
        uiLocalNotificationDateInterpretation,
    AndroidScheduleMode? androidScheduleMode,
    String? payload,
    DateTimeComponents? matchDateTimeComponents,
  }) {
    return _plugin.zonedSchedule(
      id,
      title,
      body,
      scheduledDate,
      notificationDetails,
      uiLocalNotificationDateInterpretation:
          uiLocalNotificationDateInterpretation,
      androidScheduleMode: androidScheduleMode,
      payload: payload,
      matchDateTimeComponents: matchDateTimeComponents,
    );
  }

  @override
  Future<void> cancel(int id) => _plugin.cancel(id);
}

/// GutGuard Mobile — Local Notification Service.
///
/// Schedules daily inexact meal logging reminders on Android without
/// requiring exact-alarm permissions. Supports tap-to-open meal logging
/// across foreground, background, and terminated app states.
class NotificationService {
  static NotificationGateway _gateway = _PluginNotificationGateway();
  static bool _initialized = false;
  static bool _tzInitialized = false;

  /// Reactive pending meal type triggered by tapping a notification.
  static final ValueNotifier<String?> pendingMealType =
      ValueNotifier<String?>(null);

  static const String channelId = 'gutguard_meal_reminders';
  static const String channelName = 'Meal Routine Reminders';
  static const String channelDescription =
      'Daily reminders to log your meals in GutGuard.';

  static const Map<String, int> mealIds = {
    'breakfast_time': 101,
    'lunch_time': 102,
    'snack_time': 103,
    'dinner_time': 104,
  };

  static const Map<String, String> mealPayloads = {
    'breakfast_time': 'breakfast',
    'lunch_time': 'lunch',
    'snack_time': 'snack',
    'dinner_time': 'dinner',
  };

  static const Map<String, String> mealLabels = {
    'breakfast_time': 'Breakfast',
    'lunch_time': 'Lunch',
    'snack_time': 'Evening Snack',
    'dinner_time': 'Dinner',
  };

  static const Map<String, (String, String)> mealMessages = {
    'breakfast_time': (
      'GutGuard • Breakfast',
      'Good morning! Have you had breakfast? Take a moment to log your meal.',
    ),
    'lunch_time': (
      'GutGuard • Lunch',
      "It's lunchtime! Remember to log your meal when you're ready.",
    ),
    'snack_time': (
      'GutGuard • Evening Snack',
      'Time for your evening snack. You can record it in GutGuard.',
    ),
    'dinner_time': (
      'GutGuard • Dinner',
      'Your dinner reminder is here. Take a moment to update your meal journal.',
    ),
  };

  static const String _perMealPrefPrefix = 'gutguard_reminder_enabled_';

  /// Swap gateway for unit testing; resets initialization flag.
  @visibleForTesting
  static void setGatewayForTesting(NotificationGateway gateway) {
    _gateway = gateway;
    _initialized = false;
    pendingMealType.value = null;
  }

  /// Restore default plugin gateway after tests.
  @visibleForTesting
  static void resetForTesting() {
    _gateway = _PluginNotificationGateway();
    _initialized = false;
    pendingMealType.value = null;
  }

  /// Initialize plugin, timezone database, and cold-start notification launch.
  static Future<void> init({bool skipPlatformIfWeb = true}) async {
    if (_initialized) return;
    if (skipPlatformIfWeb && kIsWeb) return;

    if (!_tzInitialized) {
      tz_data.initializeTimeZones();
      _configureLocalTimezone();
      _tzInitialized = true;
    }

    const androidInit = AndroidInitializationSettings('@mipmap/ic_launcher');
    const initSettings = InitializationSettings(android: androidInit);

    await _gateway.initialize(
      initSettings,
      onDidReceiveNotificationResponse: (NotificationResponse response) {
        handleNotificationPayload(response.payload);
      },
    );

    final launchDetails = await _gateway.getNotificationAppLaunchDetails();
    if (launchDetails != null && launchDetails.didNotificationLaunchApp) {
      handleNotificationPayload(launchDetails.notificationResponse?.payload);
    }

    _initialized = true;
  }

  static void _configureLocalTimezone() {
    final targetOffsetMs = DateTime.now().timeZoneOffset.inMilliseconds;
    if (targetOffsetMs == 19800000) {
      try {
        tz.setLocalLocation(tz.getLocation('Asia/Kolkata'));
        return;
      } catch (_) {}
    }
    for (final loc in tz.timeZoneDatabase.locations.values) {
      if (loc.currentTimeZone.offset == targetOffsetMs) {
        tz.setLocalLocation(loc);
        return;
      }
    }
    tz.setLocalLocation(tz.UTC);
  }

  /// Record a valid meal type from a notification tap payload.
  static void handleNotificationPayload(String? payload) {
    if (payload == null) return;
    final normalized = payload.trim().toLowerCase();
    if (mealPayloads.containsValue(normalized)) {
      pendingMealType.value = normalized;
    }
  }

  /// Read and clear the pending meal type once navigation is handled.
  static String? consumePendingMealType() {
    final value = pendingMealType.value;
    pendingMealType.value = null;
    return value;
  }

  /// Check whether notifications are currently enabled at the OS level.
  static Future<bool> areNotificationsEnabled() async {
    if (kIsWeb) return false;
    if (!_initialized) await init();
    final enabled = await _gateway.areNotificationsEnabled();
    return enabled ?? true;
  }

  /// Request Android 13+ (API 33+) notification permission when enabling reminders.
  static Future<bool> requestPermissionIfNeeded() async {
    if (kIsWeb) return false;
    if (!_initialized) await init();
    final granted = await _gateway.requestNotificationsPermission();
    return granted ?? true;
  }

  /// Load per-meal enable switches from SharedPreferences (default all true).
  static Future<Map<String, bool>> loadPerMealEnabled() async {
    final prefs = await SharedPreferences.getInstance();
    return {
      for (final key in mealIds.keys)
        key: prefs.getBool('$_perMealPrefPrefix$key') ?? true,
    };
  }

  /// Persist per-meal enable switches in SharedPreferences.
  static Future<void> savePerMealEnabled(Map<String, bool> states) async {
    final prefs = await SharedPreferences.getInstance();
    for (final key in mealIds.keys) {
      await prefs.setBool('$_perMealPrefPrefix$key', states[key] ?? true);
    }
  }

  /// Schedule daily inexact notifications for enabled meals, or cancel disabled ones.
  static Future<void> syncMealReminders({
    required bool isEnabled,
    required Map<String, String> times,
    Map<String, bool>? perMealEnabled,
  }) async {
    if (kIsWeb) return;
    if (!_initialized) await init();

    if (!isEnabled) {
      await cancelAllMealReminders();
      return;
    }

    const androidDetails = AndroidNotificationDetails(
      channelId,
      channelName,
      channelDescription: channelDescription,
      importance: Importance.high,
      priority: Priority.high,
      visibility: NotificationVisibility.public,
    );
    const details = NotificationDetails(android: androidDetails);

    for (final entry in mealIds.entries) {
      final key = entry.key;
      final id = entry.value;
      final mealOn = perMealEnabled?[key] ?? true;
      final parsed = mealOn ? parseHourMinute(times[key]) : null;

      // Cancel existing alarm first to prevent duplicates on time changes.
      await _gateway.cancel(id);

      if (parsed == null) {
        continue;
      }

      final (hour, minute) = parsed;
      final scheduledDate = _nextInstanceOfTime(hour, minute);
      final msg = mealMessages[key] ??
          ('GutGuard • Meal Reminder', 'Take a moment to log your meal.');
      final payload = mealPayloads[key];

      await _gateway.zonedSchedule(
        id,
        msg.$1,
        msg.$2,
        scheduledDate,
        details,
        uiLocalNotificationDateInterpretation:
            UILocalNotificationDateInterpretation.absoluteTime,
        androidScheduleMode: AndroidScheduleMode.inexactAllowWhileIdle,
        payload: payload,
        matchDateTimeComponents: DateTimeComponents.time,
      );
    }
  }

  /// Cancel all 4 scheduled meal notifications.
  static Future<void> cancelAllMealReminders() async {
    if (kIsWeb) return;
    for (final id in mealIds.values) {
      await _gateway.cancel(id);
    }
  }

  /// Parse "HH:MM" into (hour, minute), returning null if invalid.
  static (int, int)? parseHourMinute(String? value) {
    if (value == null) return null;
    final parts = value.trim().split(':');
    if (parts.length != 2) return null;
    final hh = int.tryParse(parts[0]);
    final mm = int.tryParse(parts[1]);
    if (hh == null || mm == null || hh < 0 || hh > 23 || mm < 0 || mm > 59) {
      return null;
    }
    return (hh, mm);
  }

  /// Compute a human-readable summary of the next enabled reminder.
  static String? describeNextReminder({
    required bool isEnabled,
    required Map<String, String> times,
    Map<String, bool>? perMealEnabled,
    DateTime? nowOverride,
  }) {
    if (!isEnabled) return null;
    final now = nowOverride ?? DateTime.now();
    DateTime? bestTime;
    String? bestLabel;
    String? bestClock;

    for (final key in mealIds.keys) {
      if (!(perMealEnabled?[key] ?? true)) continue;
      final parsed = parseHourMinute(times[key]);
      if (parsed == null) continue;
      final (hh, mm) = parsed;
      var candidate = DateTime(now.year, now.month, now.day, hh, mm);
      if (!candidate.isAfter(now)) {
        candidate = candidate.add(const Duration(days: 1));
      }
      if (bestTime == null || candidate.isBefore(bestTime)) {
        bestTime = candidate;
        bestLabel = mealLabels[key] ?? key;
        bestClock =
            '${hh.toString().padLeft(2, '0')}:${mm.toString().padLeft(2, '0')}';
      }
    }

    if (bestTime == null || bestLabel == null || bestClock == null) {
      return null;
    }
    final isToday = bestTime.year == now.year &&
        bestTime.month == now.month &&
        bestTime.day == now.day;
    return '$bestLabel at $bestClock (${isToday ? 'Today' : 'Tomorrow'})';
  }

  static tz.TZDateTime _nextInstanceOfTime(int hour, int minute) {
    final now = tz.TZDateTime.now(tz.local);
    var scheduled =
        tz.TZDateTime(tz.local, now.year, now.month, now.day, hour, minute);
    if (!scheduled.isAfter(now)) {
      scheduled = scheduled.add(const Duration(days: 1));
    }
    return scheduled;
  }
}
