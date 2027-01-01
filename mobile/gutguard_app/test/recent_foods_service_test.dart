import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:gutguard_app/models/food_item.dart';
import 'package:gutguard_app/services/recent_foods_service.dart';

FoodItem _food(int id, String name, {bool isCustom = false}) => FoodItem(
      id: id,
      name: name,
      categoryName: isCustom ? 'Custom' : 'South Indian Breakfast',
      servingUnit: 'piece',
      isCustom: isCustom,
    );

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUp(() {
    SharedPreferences.setMockInitialValues({});
  });

  test('records foods most-recent-first and deduplicates', () async {
    final service = RecentFoodsService();

    await service.recordFood(_food(1, 'Idli'));
    await service.recordFood(_food(2, 'Dosa'));
    await service.recordFood(_food(1, 'Idli'));

    final loaded = await service.loadRecentFoods();
    expect(loaded.map((f) => f.name).toList(), ['Idli', 'Dosa']);
  });

  test('distinguishes custom and catalogue foods with the same id', () async {
    final service = RecentFoodsService();

    await service.recordFood(_food(1, 'Idli', isCustom: false));
    await service.recordFood(_food(1, 'Home Idli', isCustom: true));

    final loaded = await service.loadRecentFoods();
    expect(loaded.length, 2);
    expect(loaded.first.name, 'Home Idli');
  });

  test('caps stored recent foods at maxItems', () async {
    final service = RecentFoodsService();

    for (var i = 1; i <= 7; i++) {
      await service.recordFood(_food(i, 'Food $i'));
    }

    final loaded = await service.loadRecentFoods();
    expect(loaded.length, RecentFoodsService.maxItems);
    expect(loaded.first.name, 'Food 7');
    expect(loaded.last.name, 'Food 3');
  });

  test('ignores corrupted stored entries safely', () async {
    SharedPreferences.setMockInitialValues({
      'recent_foods_v1': ['not-json', '{"id": 1, "name": "Pongal"}'],
    });
    final service = RecentFoodsService();

    final loaded = await service.loadRecentFoods();
    expect(loaded.map((f) => f.name).toList(), ['Pongal']);
  });
}
