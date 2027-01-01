import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../core/routes.dart';
import '../../core/theme.dart';
import '../../providers/auth_provider.dart';
import '../../providers/theme_provider.dart';

/// GutGuard Mobile — Student Profile Screen.
///
/// Displays student account information and app settings.
/// Provides logout action with server-side token revocation.

class ProfileScreen extends StatelessWidget {
  const ProfileScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final auth = context.watch<AuthProvider>();
    final themeProvider = context.watch<ThemeProvider>();
    final user = auth.currentUser;

    return Scaffold(
      appBar: AppBar(
        title: const Text('Profile'),
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            // Avatar card
            Card(
              child: Padding(
                padding: const EdgeInsets.all(24),
                child: Column(
                  children: [
                    Container(
                      width: 80,
                      height: 80,
                      decoration: BoxDecoration(
                        color: AppColors.surfaceSubtle,
                        borderRadius: BorderRadius.circular(20),
                        border: Border.all(color: AppColors.primaryLight.withOpacity(0.4), width: 2),
                      ),
                      child: const Icon(Icons.person_outline, size: 44, color: AppColors.primary),
                    ),
                    const SizedBox(height: 14),
                    Text(
                      user?.displayName ?? 'Student',
                      style: Theme.of(context).textTheme.headlineMedium?.copyWith(
                            color: AppColors.primary,
                            fontWeight: FontWeight.bold,
                          ),
                      textAlign: TextAlign.center,
                    ),
                    const SizedBox(height: 4),
                    Text(
                      user?.email ?? '',
                      style: const TextStyle(color: AppColors.textSecondary, fontSize: 14),
                      textAlign: TextAlign.center,
                    ),
                    if (user?.studentId != null && user!.studentId!.isNotEmpty) ...[
                      const SizedBox(height: 6),
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 4),
                        decoration: BoxDecoration(
                          color: AppColors.surfaceSubtle,
                          borderRadius: BorderRadius.circular(20),
                          border: Border.all(color: AppColors.primaryLight.withOpacity(0.3)),
                        ),
                        child: Text(
                          'Student ID: ${user.studentId}',
                          style: const TextStyle(
                            fontSize: 12,
                            color: AppColors.primary,
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                      ),
                    ],
                  ],
                ),
              ),
            ),
            const SizedBox(height: 16),

            // App Navigation shortcuts
            Card(
              child: Padding(
                padding: const EdgeInsets.symmetric(vertical: 8),
                child: Column(
                  children: [
                    _buildNavTile(context, Icons.water_drop_outlined, 'Water Tracker', AppRoutes.water, AppColors.waterBlue),
                    const Divider(height: 1, indent: 56),
                    _buildNavTile(context, Icons.psychology_outlined, 'Stress Journal', AppRoutes.stress, AppColors.amberAlert),
                    const Divider(height: 1, indent: 56),
                    _buildNavTile(context, Icons.healing_outlined, 'Symptom Journal', AppRoutes.symptoms, AppColors.amberAlert),
                    const Divider(height: 1, indent: 56),
                    _buildNavTile(context, Icons.alarm_outlined, 'Meal Reminders', AppRoutes.reminders, AppColors.primary),
                    const Divider(height: 1, indent: 56),
                    _buildNavTile(context, Icons.bar_chart_outlined, 'Insights & Reports', AppRoutes.insights, AppColors.primaryLight),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 16),

            // Appearance settings
            Card(
              child: SwitchListTile(
                secondary: Icon(
                  themeProvider.isDarkMode ? Icons.dark_mode_outlined : Icons.light_mode_outlined,
                  color: Theme.of(context).colorScheme.primary,
                ),
                title: const Text('Dark Mode', style: TextStyle(fontSize: 15, fontWeight: FontWeight.w500)),
                subtitle: Text(
                  themeProvider.isDarkMode ? 'Calm dark theme enabled' : 'Light theme enabled',
                  style: const TextStyle(fontSize: 12),
                ),
                value: themeProvider.isDarkMode,
                onChanged: (value) => themeProvider.setDarkMode(value),
              ),
            ),
            const SizedBox(height: 16),

            // App info
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text('About GutGuard', style: Theme.of(context).textTheme.headlineSmall),
                    const SizedBox(height: 10),
                    _buildInfoRow('Version', '1.0.0'),
                    _buildInfoRow('Purpose', 'Student habit & routine tracking'),
                    _buildInfoRow('Project', 'MCA Smart Mobile Application'),
                    const SizedBox(height: 10),
                    const Text(
                      'GutGuard is a supportive habit-monitoring tool. It does NOT diagnose medical conditions or prescribe treatments.',
                      style: TextStyle(fontSize: 11, color: AppColors.textSecondary, height: 1.4),
                    ),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 20),

            // Sign out
            OutlinedButton.icon(
              onPressed: () => _confirmLogout(context, auth),
              icon: const Icon(Icons.logout_outlined, color: AppColors.coralNotice),
              label: const Text(
                'Sign Out',
                style: TextStyle(color: AppColors.coralNotice, fontWeight: FontWeight.bold),
              ),
              style: OutlinedButton.styleFrom(
                side: const BorderSide(color: AppColors.coralNotice, width: 1.5),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildNavTile(BuildContext context, IconData icon, String label, String route, Color color) {
    return ListTile(
      leading: Icon(icon, color: color, size: 22),
      title: Text(label, style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w500)),
      trailing: const Icon(Icons.chevron_right, color: AppColors.textSecondary, size: 20),
      onTap: () => Navigator.pushNamed(context, route),
    );
  }

  Widget _buildInfoRow(String label, String value) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: Row(
        children: [
          SizedBox(
            width: 80,
            child: Text(label, style: const TextStyle(fontSize: 12, color: AppColors.textSecondary)),
          ),
          Expanded(
            child: Text(value, style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w500)),
          ),
        ],
      ),
    );
  }

  Future<void> _confirmLogout(BuildContext context, AuthProvider auth) async {
    final confirm = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Sign Out'),
        content: const Text('Are you sure you want to sign out of GutGuard?'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Cancel')),
          ElevatedButton(
            style: ElevatedButton.styleFrom(backgroundColor: AppColors.coralNotice),
            onPressed: () => Navigator.pop(ctx, true),
            child: const Text('Sign Out'),
          ),
        ],
      ),
    );
    if (confirm == true && context.mounted) {
      await auth.logout();
      if (context.mounted) {
        Navigator.pushNamedAndRemoveUntil(context, AppRoutes.login, (route) => false);
      }
    }
  }
}
