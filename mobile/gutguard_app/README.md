# GutGuard Mobile — Flutter App

Flutter Android client for **GutGuard Mobile** (*A Smart Mobile Application for Ulcer Awareness Through Habit Monitoring Among College Students*).

For full architecture, backend API setup, database migrations, environment configuration, and medical disclaimers, see the [root README](../../README.md).

## Quick Start

```powershell
cd mobile\gutguard_app
flutter pub get
flutter run
```

- **Android Emulator:** Connects automatically to `http://10.0.2.2:5000/api` (`useEmulator = true` in `lib/core/constants.dart`).
- **Physical Device:** Set `useEmulator = false` in `lib/core/constants.dart` and set `pcLanIp` to your PC's local IPv4 address.

## Tests & Static Analysis

```powershell
flutter test --no-pub
flutter analyze --no-pub
```

## Key Packages

- `provider` — state management
- `http` — REST API client
- `flutter_secure_storage` — Android Keystore-backed token storage
- `flutter_local_notifications` — daily on-device meal reminders with reboot receivers
- `fl_chart`, `intl`, `shared_preferences`
