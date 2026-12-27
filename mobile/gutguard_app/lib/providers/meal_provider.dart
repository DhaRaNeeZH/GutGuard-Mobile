import 'package:flutter/foundation.dart';
import '../models/dashboard_summary.dart';
import '../models/food_item.dart';
import '../models/meal.dart';
import '../services/catalogue_service.dart';
import '../services/dashboard_service.dart';
import '../services/meal_service.dart';

/// GutGuard Mobile — Meal Provider.
///
/// Coordinates dashboard status, meal logging flow, catalogue search,
/// and student meal journal entries.

class MealProvider extends ChangeNotifier {
  DashboardSummary? _dashboardSummary;
  List<Meal> _journalMeals = [];
  List<CategoryItem> _categories = [];
  List<FoodItem> _searchResults = [];

  bool _isLoadingDashboard = false;
  bool _isLoadingJournal = false;
  bool _isSearching = false;
  bool _isSavingMeal = false;
  String? _errorMessage;

  DashboardSummary? get dashboardSummary => _dashboardSummary;
  List<Meal> get journalMeals => _journalMeals;
  List<CategoryItem> get categories => _categories;
  List<FoodItem> get searchResults => _searchResults;

  bool get isLoadingDashboard => _isLoadingDashboard;
  bool get isLoadingJournal => _isLoadingJournal;
  bool get isSearching => _isSearching;
  bool get isSavingMeal => _isSavingMeal;
  String? get errorMessage => _errorMessage;

  /// Load real-time dashboard summary
  Future<void> loadDashboard({String? date}) async {
    _isLoadingDashboard = true;
    _errorMessage = null;
    notifyListeners();

    try {
      _dashboardSummary = await DashboardService.getSummary(date: date);
    } catch (e) {
      _errorMessage = e.toString().replaceAll('Exception: ', '');
    } finally {
      _isLoadingDashboard = false;
      notifyListeners();
    }
  }

  /// Load student's meal journal history
  Future<void> loadJournal({String? date}) async {
    _isLoadingJournal = true;
    _errorMessage = null;
    notifyListeners();

    try {
      _journalMeals = await MealService.getMeals(date: date);
    } catch (e) {
      _errorMessage = e.toString().replaceAll('Exception: ', '');
    } finally {
      _isLoadingJournal = false;
      notifyListeners();
    }
  }

  /// Search food catalogue and custom foods
  Future<void> searchCatalogue(String query, {int? categoryId, String? categorySlug}) async {
    _isSearching = true;
    notifyListeners();

    try {
      _searchResults = await CatalogueService.searchFoods(
        query: query,
        categoryId: categoryId,
        categorySlug: categorySlug,
      );
    } catch (e) {
      _searchResults = [];
    } finally {
      _isSearching = false;
      notifyListeners();
    }
  }

  /// Load all catalogue categories
  Future<void> loadCategories() async {
    if (_categories.isNotEmpty) return;
    try {
      _categories = await CatalogueService.getCategories();
      notifyListeners();
    } catch (_) {}
  }

  /// Log a new meal, then refresh both dashboard and journal
  Future<bool> createMeal({
    required String mealType,
    required DateTime mealTime,
    int? hungerBefore,
    int? fullnessAfter,
    String? notes,
    required List<MealItemEntry> items,
    List<String> contextTags = const [],
  }) async {
    _isSavingMeal = true;
    _errorMessage = null;
    notifyListeners();

    try {
      await MealService.createMeal(
        mealType: mealType,
        mealTime: mealTime,
        hungerBefore: hungerBefore,
        fullnessAfter: fullnessAfter,
        notes: notes,
        items: items,
        contextTags: contextTags,
      );
      // Refresh dashboard and journal automatically
      await loadDashboard();
      await loadJournal();
      _isSavingMeal = false;
      notifyListeners();
      return true;
    } catch (e) {
      _errorMessage = e.toString().replaceAll('Exception: ', '');
      _isSavingMeal = false;
      notifyListeners();
      return false;
    }
  }

  /// Delete a meal, then refresh dashboard and journal
  Future<bool> deleteMeal(int mealId) async {
    try {
      final success = await MealService.deleteMeal(mealId);
      if (success) {
        _journalMeals.removeWhere((m) => m.id == mealId);
        await loadDashboard();
        notifyListeners();
        return true;
      }
      return false;
    } catch (e) {
      _errorMessage = e.toString().replaceAll('Exception: ', '');
      notifyListeners();
      return false;
    }
  }

  /// Create a custom food item
  Future<FoodItem?> createCustomFood({
    required String name,
    required String categoryName,
    String servingUnit = 'serving',
    int? spiceLevel,
  }) async {
    try {
      final food = await CatalogueService.createCustomFood(
        name: name,
        categoryName: categoryName,
        servingUnit: servingUnit,
        spiceLevel: spiceLevel,
      );
      return food;
    } catch (e) {
      _errorMessage = e.toString().replaceAll('Exception: ', '');
      notifyListeners();
      return null;
    }
  }

  void clearSearch() {
    _searchResults = [];
    notifyListeners();
  }
}

