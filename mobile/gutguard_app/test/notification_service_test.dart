import 'package:flutter/material.dart';
import 'package:flutter_local_notifications/flutter_local_notifications.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
// ignore: depend_on_referenced_packages
import 'package:timezone/timezone.dart' as tz;

import 'package:gutguard_app/providers/meal_provider.dart';
import 'package:gutguard_app/screens/meals/log_meal_screen.dart';
import 'package:gutguard_app/services/notification_service.dart';

class _ScheduledCall {
  final int id;
  final String? title;
  final String? body;
  final tz.TZDateTime scheduledDate;
  final NotificationDetails details;
  final AndroidScheduleMode? scheduleMode;
  final String? payload;
  final DateTimeComponents? matchComponents;

  _ScheduledCall({
    required this.id,
    required this.title,
    required this.body,
    required this.scheduledDate,
    required this.details,
    required this.scheduleMode,
    required this.payload,
    required this.matchComponents,
  });
}

class _FakeNotificationGateway implements NotificationGateway {
  bool initialized = false;
  bool notificationsEnabled = true;
  bool permissionGrantResult = true;
  NotificationAppLaunchDetails? launchDetails;
  DidReceiveNotificationResponseCallback? tapCallback;

  final List<_ScheduledCall> scheduledCalls = [];
  final List<int> cancelledIds = [];

  @override
  Future<bool?> initialize(
    InitializationSettings settings, {
    DidReceiveNotificationResponseCallback? onDidReceiveNotificationResponse,
  }) async {
    initialized = true;
    tapCallback = onDidReceiveNotificationResponse;
    return true;
  }

  @override
  Future<NotificationAppLaunchDetails?> getNotificationAppLaunchDetails() async {
    return launchDetails;
  }

  @override
  Future<bool?> areNotificationsEnabled() async => notificationsEnabled;

  @override
  Future<bool?> requestNotificationsPermission() async => permissionGrantResult;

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
  }) async {
    scheduledCalls.add(
      _ScheduledCall(
        id: id,
        title: title,
        body: body,
        scheduledDate: scheduledDate,
        details: notificationDetails,
        scheduleMode: androidScheduleMode,
        payload: payload,
        matchComponents: matchDateTimeComponents,
      ),
    );
  }

  @override
  Future<void> cancel(int id) async {
    cancelledIds.add(id);
  }
}

void main() {
  late _FakeNotificationGateway gateway;

  const defaultTimes = {
    'breakfast_time': '08:00',
    'lunch_time': '13:00',
    'snack_time': '17:00',
    'dinner_time': '20:00',
  };

  setUp(() {
    gateway = _FakeNotificationGateway();
    NotificationService.setGatewayForTesting(gateway);
  });

  tearDown(() {
    NotificationService.resetForTesting();
  });

  test('1. Initializes plugin and captures terminated cold-start tap payload', () async {
    gateway.launchDetails = const NotificationAppLaunchDetails(
      true,
      notificationResponse: NotificationResponse(
        notificationResponseType: NotificationResponseType.selectedNotification,
        id: 102,
        payload: 'lunch',
      ),
    );

    await NotificationService.init(skipPlatformIfWeb: false);

    expect(gateway.initialized, isTrue);
    expect(NotificationService.pendingMealType.value, 'lunch');
    expect(NotificationService.consumePendingMealType(), 'lunch');
    expect(NotificationService.pendingMealType.value, isNull);
  });

  test('2. Uses 4 unique reminder IDs and schedules all 4 with inexact mode and payloads', () async {
    expect(NotificationService.mealIds.values.toSet().length, 4);

    await NotificationService.init(skipPlatformIfWeb: false);
    await NotificationService.syncMealReminders(
      isEnabled: true,
      times: defaultTimes,
    );

    expect(gateway.scheduledCalls.length, 4);
    expect(
      gateway.scheduledCalls.map((c) => c.id).toSet(),
      {101, 102, 103, 104},
    );
    expect(
      gateway.scheduledCalls.map((c) => c.payload).toSet(),
      {'breakfast', 'lunch', 'snack', 'dinner'},
    );
    for (final call in gateway.scheduledCalls) {
      expect(call.scheduleMode, AndroidScheduleMode.inexactAllowWhileIdle);
      expect(call.matchComponents, DateTimeComponents.time);
      expect(call.details.android?.channelId, NotificationService.channelId);
      expect((call.body ?? '').toLowerCase(), isNot(contains('ulcer')));
    }
  });

  test('3. Disabling master switch cancels all 4 notifications', () async {
    await NotificationService.init(skipPlatformIfWeb: false);
    await NotificationService.syncMealReminders(
      isEnabled: false,
      times: defaultTimes,
    );

    expect(gateway.scheduledCalls, isEmpty);
    expect(gateway.cancelledIds.toSet(), {101, 102, 103, 104});
  });

  test('4. Disabling individual meal cancels only that meal and schedules others', () async {
    await NotificationService.init(skipPlatformIfWeb: false);
    await NotificationService.syncMealReminders(
      isEnabled: true,
      times: defaultTimes,
      perMealEnabled: const {
        'breakfast_time': true,
        'lunch_time': false,
        'snack_time': true,
        'dinner_time': true,
      },
    );

    expect(gateway.scheduledCalls.map((c) => c.payload).toSet(), {'breakfast', 'snack', 'dinner'});
    expect(gateway.cancelledIds, contains(102));
  });

  test('5. Changing reminder time cancels prior ID before rescheduling (no duplicates)', () async {
    await NotificationService.init(skipPlatformIfWeb: false);
    await NotificationService.syncMealReminders(
      isEnabled: true,
      times: defaultTimes,
    );
    gateway.cancelledIds.clear();
    gateway.scheduledCalls.clear();

    await NotificationService.syncMealReminders(
      isEnabled: true,
      times: {...defaultTimes, 'dinner_time': '20:45'},
    );

    expect(gateway.cancelledIds, containsAll([101, 102, 103, 104]));
    final dinnerCall = gateway.scheduledCalls.firstWhere((c) => c.id == 104);
    expect(dinnerCall.scheduledDate.hour, 20);
    expect(dinnerCall.scheduledDate.minute, 45);
  });

  test('6. Foreground/background notification tap callback sets pending meal type', () async {
    await NotificationService.init(skipPlatformIfWeb: false);

    gateway.tapCallback?.call(
      const NotificationResponse(
        notificationResponseType: NotificationResponseType.selectedNotification,
        id: 103,
        payload: 'snack',
      ),
    );

    expect(NotificationService.pendingMealType.value, 'snack');
    NotificationService.handleNotificationPayload('invalid_payload');
    expect(NotificationService.pendingMealType.value, 'snack');
  });

  test('7. Permission-denied state is surfaced accurately', () async {
    gateway.notificationsEnabled = false;
    gateway.permissionGrantResult = false;
    await NotificationService.init(skipPlatformIfWeb: false);

    expect(await NotificationService.areNotificationsEnabled(), isFalse);
    expect(await NotificationService.requestPermissionIfNeeded(), isFalse);
  });

  test('8. Next configured reminder summary picks earliest upcoming enabled meal', () {
    final now = DateTime(2026, 12, 16, 14, 0);
    final next = NotificationService.describeNextReminder(
      isEnabled: true,
      times: defaultTimes,
      nowOverride: now,
    );
    expect(next, 'Evening Snack at 17:00 (Today)');

    final lateNow = DateTime(2026, 12, 16, 22, 0);
    final tomorrowNext = NotificationService.describeNextReminder(
      isEnabled: true,
      times: defaultTimes,
      nowOverride: lateNow,
    );
    expect(tomorrowNext, 'Breakfast at 08:00 (Tomorrow)');
  });

  testWidgets('9. LogMealScreen preselects mealType from notification payload', (tester) async {
    await tester.pumpWidget(
      ChangeNotifierProvider(
        create: (_) => MealProvider(),
        child: const MaterialApp(
          home: LogMealScreen(initialMealType: 'dinner'),
        ),
      ),
    );

    final dinnerChip = tester.widget<ChoiceChip>(
      find.widgetWithText(ChoiceChip, 'Dinner'),
    );
    final breakfastChip = tester.widget<ChoiceChip>(
      find.widgetWithText(ChoiceChip, 'Breakfast'),
    );
    expect(dinnerChip.selected, isTrue);
    expect(breakfastChip.selected, isFalse);
  });
}
