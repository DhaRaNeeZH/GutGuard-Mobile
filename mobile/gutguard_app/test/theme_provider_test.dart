import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:gutguard_app/providers/theme_provider.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUp(() {
    SharedPreferences.setMockInitialValues({});
  });

  test('defaults to light mode when no preference is stored', () async {
    final provider = ThemeProvider();
    await provider.loadTheme();
    expect(provider.isDarkMode, isFalse);
    expect(provider.themeMode, ThemeMode.light);
  });

  test('toggles and persists dark mode preference across reloads', () async {
    final provider = ThemeProvider();
    await provider.setDarkMode(true);
    expect(provider.isDarkMode, isTrue);
    expect(provider.themeMode, ThemeMode.dark);

    final reloaded = ThemeProvider();
    await reloaded.loadTheme();
    expect(reloaded.isDarkMode, isTrue);
    expect(reloaded.themeMode, ThemeMode.dark);

    await reloaded.toggleTheme();
    expect(reloaded.isDarkMode, isFalse);
    expect(reloaded.themeMode, ThemeMode.light);
  });
}
