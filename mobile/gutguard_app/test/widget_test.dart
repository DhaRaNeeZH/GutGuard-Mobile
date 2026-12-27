import 'package:flutter_test/flutter_test.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:gutguard_app/app.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  testWidgets('GutGuard root application smoke test', (WidgetTester tester) async {
    FlutterSecureStorage.setMockInitialValues({});

    // Build the GutGuard application and trigger a frame.
    await tester.pumpWidget(const GutGuardApp());

    // Verify the root widget is mounted and app title is displayed.
    expect(find.byType(GutGuardApp), findsOneWidget);
    expect(find.text('GutGuard'), findsOneWidget);
  });
}
