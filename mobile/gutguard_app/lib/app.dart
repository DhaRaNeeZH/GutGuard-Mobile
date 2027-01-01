import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'core/constants.dart';
import 'core/routes.dart';
import 'core/theme.dart';
import 'providers/auth_provider.dart';
import 'providers/meal_provider.dart';
import 'providers/theme_provider.dart';
import 'screens/auth/login_screen.dart';
import 'screens/auth/register_screen.dart';
import 'screens/dashboard/dashboard_screen.dart';
import 'screens/meals/food_search_dialog.dart';
import 'screens/meals/log_meal_screen.dart';
import 'screens/meals/meal_journal_screen.dart';
import 'screens/water/water_screen.dart';
import 'screens/stress/stress_screen.dart';
import 'screens/symptoms/symptoms_screen.dart';
import 'screens/reminders/reminders_screen.dart';
import 'screens/profile/profile_screen.dart';
import 'screens/reports/reports_screen.dart';
import 'services/notification_service.dart';

/// GutGuard Mobile — Root Application Widget.
///
/// Sets up MultiProvider state injection, Material 3 theming,
/// and named application routes for all 16 screens.

class GutGuardApp extends StatelessWidget {
  static final GlobalKey<NavigatorState> navigatorKey =
      GlobalKey<NavigatorState>();

  const GutGuardApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MultiProvider(
      providers: [
        ChangeNotifierProvider(create: (_) => AuthProvider()..checkAuthStatus()),
        ChangeNotifierProvider(create: (_) => MealProvider()),
        ChangeNotifierProvider(create: (_) => ThemeProvider()..loadTheme()),
      ],
      child: Consumer<ThemeProvider>(
        builder: (context, themeProvider, _) => MaterialApp(
          navigatorKey: navigatorKey,
          title: AppConstants.appName,
          debugShowCheckedModeBanner: false,
          theme: AppTheme.lightTheme,
          darkTheme: AppTheme.darkTheme,
          themeMode: themeProvider.themeMode,
          builder: (context, child) => _NotificationNavigationBridge(
            child: child ?? const SizedBox.shrink(),
          ),
          home: const AuthWrapper(),
          routes: {
            // Auth
            AppRoutes.login: (_) => const LoginScreen(),
            AppRoutes.register: (_) => const RegisterScreen(),
            // Main shell (with bottom nav)
            AppRoutes.dashboard: (_) => const MainShell(),
            // Meal flows (pushed over shell)
            AppRoutes.logMeal: (ctx) => LogMealScreen(
                  initialMealType:
                      ModalRoute.of(ctx)?.settings.arguments as String?,
                ),
            AppRoutes.foodSearch: (_) => const FoodSearchScreen(),
            AppRoutes.mealJournal: (_) => const MealJournalScreen(),
            // Feature screens (pushed over shell)
            AppRoutes.water: (_) => const WaterScreen(),
            AppRoutes.stress: (_) => const StressScreen(),
            AppRoutes.symptoms: (_) => const SymptomsScreen(),
            AppRoutes.reminders: (_) => const RemindersScreen(),
            AppRoutes.profile: (_) => const ProfileScreen(),
            AppRoutes.insights: (_) => const InsightsScreen(),
            AppRoutes.reports: (_) => const InsightsScreen(),
          },
        ),
      ),
    );
  }
}

/// Persistent listener inside MaterialApp.builder so notification taps work
/// across foreground, background, terminated launch, and post-login redirects.
class _NotificationNavigationBridge extends StatefulWidget {
  final Widget child;
  const _NotificationNavigationBridge({required this.child});

  @override
  State<_NotificationNavigationBridge> createState() =>
      _NotificationNavigationBridgeState();
}

class _NotificationNavigationBridgeState
    extends State<_NotificationNavigationBridge> {
  bool _isNavigatingFromNotification = false;

  @override
  void initState() {
    super.initState();
    NotificationService.pendingMealType.addListener(_onPendingChanged);
  }

  @override
  void dispose() {
    NotificationService.pendingMealType.removeListener(_onPendingChanged);
    super.dispose();
  }

  void _onPendingChanged() {
    if (!mounted) return;
    _maybeNavigate();
  }

  void _maybeNavigate() {
    if (_isNavigatingFromNotification) return;
    final auth = context.read<AuthProvider>();
    if (!auth.isInitialized || !auth.isAuthenticated) return;
    final mealType = NotificationService.consumePendingMealType();
    if (mealType == null) return;

    _isNavigatingFromNotification = true;
    WidgetsBinding.instance.addPostFrameCallback((_) async {
      try {
        await GutGuardApp.navigatorKey.currentState?.push(
          MaterialPageRoute(
            builder: (_) => LogMealScreen(initialMealType: mealType),
          ),
        );
      } finally {
        _isNavigatingFromNotification = false;
      }
    });
  }

  @override
  Widget build(BuildContext context) {
    final auth = context.watch<AuthProvider>();
    if (auth.isInitialized && auth.isAuthenticated) {
      _maybeNavigate();
    }
    return widget.child;
  }
}

/// Dynamic gatekeeper widget routing to MainShell or Login based on JWT session.
class AuthWrapper extends StatelessWidget {
  const AuthWrapper({super.key});

  @override
  Widget build(BuildContext context) {
    final auth = context.watch<AuthProvider>();

    if (!auth.isInitialized) {
      return Scaffold(
        body: Center(
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              Container(
                width: 72,
                height: 72,
                decoration: BoxDecoration(
                  color: AppColors.surfaceSubtle,
                  borderRadius: BorderRadius.circular(20),
                  border: Border.all(color: AppColors.primaryLight.withOpacity(0.3), width: 1.5),
                ),
                child: const Icon(
                  Icons.shield_outlined,
                  size: 42,
                  color: AppColors.primary,
                ),
              ),
              const SizedBox(height: 20),
              const Text(
                AppConstants.appName,
                style: TextStyle(
                  fontSize: 22,
                  fontWeight: FontWeight.bold,
                  color: AppColors.primary,
                ),
              ),
              const SizedBox(height: 8),
              const SizedBox(
                width: 24,
                height: 24,
                child: CircularProgressIndicator(strokeWidth: 2, color: AppColors.primary),
              ),
            ],
          ),
        ),
      );
    }

    if (auth.isAuthenticated) {
      return const MainShell();
    }

    return const LoginScreen();
  }
}

/// MainShell: Persistent bottom navigation bar wrapping the 5 primary screens.
///
/// Tab 0 — Dashboard (home)
/// Tab 1 — Meal Journal
/// Tab 2 — Water Tracker
/// Tab 3 — Insights
/// Tab 4 — Profile
class MainShell extends StatefulWidget {
  final int initialIndex;
  const MainShell({super.key, this.initialIndex = 0});

  @override
  State<MainShell> createState() => _MainShellState();
}

class _MainShellState extends State<MainShell> {
  late int _currentIndex;

  // The 5 bottom-nav tabs. Keep them in a list so the state is preserved.
  static const List<Widget> _screens = [
    DashboardScreen(),
    MealJournalScreen(),
    WaterScreen(),
    InsightsScreen(),
    ProfileScreen(),
  ];

  @override
  void initState() {
    super.initState();
    _currentIndex = widget.initialIndex;
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: IndexedStack(
        index: _currentIndex,
        children: _screens,
      ),
      bottomNavigationBar: BottomNavigationBar(
        currentIndex: _currentIndex,
        onTap: (index) => setState(() => _currentIndex = index),
        items: const [
          BottomNavigationBarItem(
            icon: Icon(Icons.home_outlined),
            activeIcon: Icon(Icons.home),
            label: 'Home',
          ),
          BottomNavigationBarItem(
            icon: Icon(Icons.menu_book_outlined),
            activeIcon: Icon(Icons.menu_book),
            label: 'Journal',
          ),
          BottomNavigationBarItem(
            icon: Icon(Icons.water_drop_outlined),
            activeIcon: Icon(Icons.water_drop),
            label: 'Water',
          ),
          BottomNavigationBarItem(
            icon: Icon(Icons.bar_chart_outlined),
            activeIcon: Icon(Icons.bar_chart),
            label: 'Insights',
          ),
          BottomNavigationBarItem(
            icon: Icon(Icons.person_outline),
            activeIcon: Icon(Icons.person),
            label: 'Profile',
          ),
        ],
      ),
    );
  }
}
