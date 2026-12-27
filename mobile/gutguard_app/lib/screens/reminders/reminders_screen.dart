import 'dart:convert';
import 'package:flutter/material.dart';
import '../../core/theme.dart';
import '../../services/api_client.dart';
import '../../services/notification_service.dart';

/// GutGuard Mobile — Reminder Settings Screen.
///
/// Student configures preferred meal reminder times (HH:MM) and per-meal
/// toggles. Backend stores schedule preferences; NotificationService schedules
/// daily inexact Android notifications.
class RemindersScreen extends StatefulWidget {
  const RemindersScreen({super.key});

  @override
  State<RemindersScreen> createState() => _RemindersScreenState();
}

class _RemindersScreenState extends State<RemindersScreen>
    with WidgetsBindingObserver {
  bool _isLoading = true;
  bool _isSaving = false;
  bool _osNotificationsEnabled = true;
  String? _errorMessage;

  bool _isEnabled = true;
  Map<String, bool> _perMealEnabled = {
    'breakfast_time': true,
    'lunch_time': true,
    'snack_time': true,
    'dinner_time': true,
  };

  final Map<String, TextEditingController> _controllers = {
    'breakfast_time': TextEditingController(text: '08:00'),
    'lunch_time': TextEditingController(text: '13:00'),
    'snack_time': TextEditingController(text: '17:00'),
    'dinner_time': TextEditingController(text: '20:00'),
  };

  static const List<Map<String, String>> _mealFields = [
    {'key': 'breakfast_time', 'label': 'Breakfast', 'icon': 'wb_sunny'},
    {'key': 'lunch_time', 'label': 'Lunch', 'icon': 'lunch_dining'},
    {'key': 'snack_time', 'label': 'Evening Snack', 'icon': 'cookie'},
    {'key': 'dinner_time', 'label': 'Dinner', 'icon': 'nightlight'},
  ];

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _loadReminders();
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    for (final c in _controllers.values) {
      c.dispose();
    }
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) {
      _refreshPermissionStatus();
    }
  }

  Map<String, String> _currentTimesMap() => {
        for (final entry in _controllers.entries) entry.key: entry.value.text.trim(),
      };

  Future<void> _refreshPermissionStatus() async {
    final enabled = await NotificationService.areNotificationsEnabled();
    if (mounted) {
      setState(() => _osNotificationsEnabled = enabled);
    }
  }

  Future<void> _syncDeviceAlarms() async {
    await NotificationService.savePerMealEnabled(_perMealEnabled);
    await NotificationService.syncMealReminders(
      isEnabled: _isEnabled,
      times: _currentTimesMap(),
      perMealEnabled: _perMealEnabled,
    );
  }

  Future<void> _loadReminders() async {
    setState(() {
      _isLoading = true;
      _errorMessage = null;
    });
    try {
      final perMeal = await NotificationService.loadPerMealEnabled();
      final osEnabled = await NotificationService.areNotificationsEnabled();
      final response = await ApiClient.get('/reminders');
      if (response.statusCode == 200) {
        final data = jsonDecode(response.body)['reminders'] as Map<String, dynamic>;
        if (!mounted) return;
        setState(() {
          _perMealEnabled = perMeal;
          _osNotificationsEnabled = osEnabled;
          _isEnabled = data['is_enabled'] as bool? ?? true;
          for (final key in _controllers.keys) {
            if (data[key] != null) {
              _controllers[key]!.text = data[key] as String;
            }
          }
        });
        await _syncDeviceAlarms();
      } else {
        if (mounted) {
          setState(() => _errorMessage = 'Failed to load reminder settings.');
        }
      }
    } catch (e) {
      if (mounted) {
        setState(() => _errorMessage = 'Network error.');
      }
    } finally {
      if (mounted) {
        setState(() => _isLoading = false);
      }
    }
  }

  Future<void> _saveReminders() async {
    for (final entry in _controllers.entries) {
      final value = entry.value.text.trim();
      if (NotificationService.parseHourMinute(value) == null) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Invalid time format: "$value". Use HH:MM (e.g. 08:30)')),
        );
        return;
      }
    }

    setState(() => _isSaving = true);
    try {
      final body = <String, dynamic>{'is_enabled': _isEnabled};
      for (final entry in _controllers.entries) {
        body[entry.key] = entry.value.text.trim();
      }
      final response = await ApiClient.put('/reminders', body: body);
      if (response.statusCode == 200) {
        if (_isEnabled) {
          final granted = await NotificationService.requestPermissionIfNeeded();
          if (mounted) setState(() => _osNotificationsEnabled = granted);
        }
        await _syncDeviceAlarms();
        if (mounted) {
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(
              content: Text(
                _isEnabled
                    ? 'Reminder preferences saved and scheduled.'
                    : 'Meal reminders turned off.',
              ),
              backgroundColor: AppColors.primary,
              behavior: SnackBarBehavior.floating,
            ),
          );
        }
      } else {
        final error = jsonDecode(response.body)['error'] ?? 'Failed to save.';
        if (mounted) {
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(content: Text(error), backgroundColor: AppColors.coralNotice),
          );
        }
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Network error.')));
      }
    } finally {
      if (mounted) {
        setState(() => _isSaving = false);
      }
    }
  }

  Future<void> _pickTime(String fieldKey, String label) async {
    final current = _controllers[fieldKey]!.text.trim();
    final parsed = NotificationService.parseHourMinute(current) ?? (8, 0);
    final initialTime = TimeOfDay(hour: parsed.$1, minute: parsed.$2);
    final picked = await showTimePicker(
      context: context,
      initialTime: initialTime,
      helpText: 'Pick $label reminder time',
    );
    if (picked != null) {
      final hh = picked.hour.toString().padLeft(2, '0');
      final mm = picked.minute.toString().padLeft(2, '0');
      setState(() => _controllers[fieldKey]!.text = '$hh:$mm');
      await _syncDeviceAlarms();
    }
  }

  IconData _getIconForMeal(String iconName) {
    switch (iconName) {
      case 'wb_sunny':
        return Icons.wb_sunny_outlined;
      case 'lunch_dining':
        return Icons.lunch_dining_outlined;
      case 'nightlight':
        return Icons.nightlight_round_outlined;
      case 'cookie':
      default:
        return Icons.cookie_outlined;
    }
  }

  @override
  Widget build(BuildContext context) {
    final nextSummary = NotificationService.describeNextReminder(
      isEnabled: _isEnabled,
      times: _currentTimesMap(),
      perMealEnabled: _perMealEnabled,
    );

    return Scaffold(
      appBar: AppBar(
        title: const Row(
          children: [
            Icon(Icons.alarm_outlined, color: AppColors.primary, size: 22),
            SizedBox(width: 10),
            Text('Meal Reminders'),
          ],
        ),
        actions: [
          TextButton(
            onPressed: _isSaving ? null : _saveReminders,
            child: _isSaving
                ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2))
                : const Text('Save', style: TextStyle(fontWeight: FontWeight.bold)),
          ),
        ],
      ),
      body: _isLoading
          ? const Center(child: CircularProgressIndicator())
          : SingleChildScrollView(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  if (!_osNotificationsEnabled) ...[
                    Container(
                      padding: const EdgeInsets.all(12),
                      decoration: BoxDecoration(
                        color: AppColors.amberAlert.withValues(alpha: 0.08),
                        borderRadius: BorderRadius.circular(12),
                        border: Border.all(color: AppColors.amberAlert.withValues(alpha: 0.35)),
                      ),
                      child: Row(
                        children: [
                          const Icon(Icons.notifications_off_outlined, color: AppColors.amberAlert, size: 22),
                          const SizedBox(width: 10),
                          const Expanded(
                            child: Text(
                              'Notifications are currently disabled in Android settings. Allow permission to receive meal reminders.',
                              style: TextStyle(fontSize: 12, color: AppColors.textPrimary),
                            ),
                          ),
                          TextButton(
                            onPressed: () async {
                              final granted = await NotificationService.requestPermissionIfNeeded();
                              if (mounted) {
                                setState(() => _osNotificationsEnabled = granted);
                              }
                            },
                            child: const Text('Allow'),
                          ),
                        ],
                      ),
                    ),
                    const SizedBox(height: 14),
                  ],

                  // Master toggle + Next reminder status
                  Card(
                    child: Column(
                      children: [
                        SwitchListTile(
                          title: const Text(
                            'Enable Meal Reminders',
                            style: TextStyle(fontWeight: FontWeight.bold),
                          ),
                          subtitle: Text(
                            _isEnabled
                                ? (nextSummary != null
                                    ? 'Next: $nextSummary'
                                    : 'No individual meals enabled below')
                                : 'Reminders are paused. Toggle on to receive daily alerts.',
                            style: TextStyle(
                              fontSize: 12,
                              color: _isEnabled ? AppColors.primary : AppColors.textSecondary,
                            ),
                          ),
                          value: _isEnabled,
                          onChanged: (val) async {
                            setState(() => _isEnabled = val);
                            if (val) {
                              final granted = await NotificationService.requestPermissionIfNeeded();
                              if (mounted) setState(() => _osNotificationsEnabled = granted);
                            }
                            await _syncDeviceAlarms();
                          },
                          activeThumbColor: AppColors.primary,
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(height: 16),

                  // Time pickers + per-meal switches
                  Card(
                    child: Padding(
                      padding: const EdgeInsets.all(16),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text('Daily Schedule', style: Theme.of(context).textTheme.headlineSmall),
                          const SizedBox(height: 4),
                          const Text(
                            'Tap a time to edit, or toggle individual meals on and off.',
                            style: TextStyle(fontSize: 12, color: AppColors.textSecondary),
                          ),
                          const SizedBox(height: 14),
                          ..._mealFields.map((field) {
                            final key = field['key']!;
                            final label = field['label']!;
                            final icon = field['icon']!;
                            final mealOn = _isEnabled && (_perMealEnabled[key] ?? true);
                            return Padding(
                              padding: const EdgeInsets.only(bottom: 10),
                              child: Container(
                                padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                                decoration: BoxDecoration(
                                  color: mealOn ? AppColors.surface : AppColors.background,
                                  borderRadius: BorderRadius.circular(12),
                                  border: Border.all(color: AppColors.borderInteractive),
                                ),
                                child: Row(
                                  children: [
                                    Icon(
                                      _getIconForMeal(icon),
                                      color: mealOn ? AppColors.primary : AppColors.textSecondary,
                                      size: 22,
                                    ),
                                    const SizedBox(width: 12),
                                    Expanded(
                                      child: InkWell(
                                        onTap: mealOn ? () => _pickTime(key, label) : null,
                                        child: Column(
                                          crossAxisAlignment: CrossAxisAlignment.start,
                                          children: [
                                            Text(
                                              label,
                                              style: TextStyle(
                                                fontWeight: FontWeight.w600,
                                                fontSize: 15,
                                                color: mealOn ? AppColors.textPrimary : AppColors.textSecondary,
                                              ),
                                            ),
                                            Text(
                                              _controllers[key]!.text,
                                              style: TextStyle(
                                                fontSize: 16,
                                                fontWeight: FontWeight.bold,
                                                color: mealOn ? AppColors.primary : AppColors.textSecondary,
                                              ),
                                            ),
                                          ],
                                        ),
                                      ),
                                    ),
                                    Switch(
                                      value: _perMealEnabled[key] ?? true,
                                      activeThumbColor: AppColors.primary,
                                      onChanged: _isEnabled
                                          ? (val) async {
                                              setState(() => _perMealEnabled[key] = val);
                                              await _syncDeviceAlarms();
                                            }
                                          : null,
                                    ),
                                  ],
                                ),
                              ),
                            );
                          }),
                        ],
                      ),
                    ),
                  ),
                  const SizedBox(height: 16),

                  if (_errorMessage != null)
                    Padding(
                      padding: const EdgeInsets.only(bottom: 8),
                      child: Text(_errorMessage!, style: const TextStyle(color: AppColors.coralNotice, fontSize: 13)),
                    ),

                  ElevatedButton.icon(
                    onPressed: _isSaving ? null : _saveReminders,
                    icon: _isSaving
                        ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                        : const Icon(Icons.save_outlined),
                    label: Text(_isSaving ? 'Saving...' : 'Save Reminder Settings'),
                  ),
                  const SizedBox(height: 14),

                  const Text(
                    'How reminders work: Notifications are scheduled on your device using battery-friendly daily triggers and open the matching meal logger when tapped. Delivery timing may vary slightly depending on Android battery optimization.',
                    style: TextStyle(fontSize: 11, color: AppColors.textSecondary, height: 1.4),
                    textAlign: TextAlign.center,
                  ),
                ],
              ),
            ),
    );
  }
}
