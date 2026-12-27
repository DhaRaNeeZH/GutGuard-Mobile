import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import '../../core/theme.dart';
import '../../services/api_client.dart';

/// GutGuard Mobile — Water Tracking Screen.
///
/// Tracks daily water intake in ml. Quick-add buttons + custom entry.
/// Illustrative default target of 2500 ml (not a medical prescription).

class WaterScreen extends StatefulWidget {
  const WaterScreen({super.key});

  @override
  State<WaterScreen> createState() => _WaterScreenState();
}

class _WaterScreenState extends State<WaterScreen> {
  bool _isLoading = true;
  bool _isLogging = false;
  double _totalMl = 0;
  final double _targetMl = 2500;
  List<Map<String, dynamic>> _logs = [];
  String? _errorMessage;

  @override
  void initState() {
    super.initState();
    _loadWaterData();
  }

  Future<void> _loadWaterData() async {
    setState(() {
      _isLoading = true;
      _errorMessage = null;
    });
    try {
      final tzOffset = DateTime.now().timeZoneOffset.inMinutes;
      final response = await ApiClient.get('/water?tz_offset=$tzOffset');
      if (response.statusCode == 200) {
        final data = jsonDecode(response.body) as Map<String, dynamic>;
        setState(() {
          _totalMl = (data['total_ml'] as num?)?.toDouble() ?? 0;
          _logs = List<Map<String, dynamic>>.from(data['logs'] ?? []);
        });
      } else {
        setState(() => _errorMessage = 'Failed to load water data.');
      }
    } catch (e) {
      setState(() => _errorMessage = 'Network error. Please ensure the backend is running.');
    } finally {
      setState(() => _isLoading = false);
    }
  }

  Future<void> _logWater(double quantity, {String? notes}) async {
    setState(() => _isLogging = true);
    try {
      final response = await ApiClient.post('/water', body: {
        'quantity': quantity,
        'unit': 'ml',
        if (notes != null && notes.isNotEmpty) 'notes': notes,
      });
      if (response.statusCode == 201) {
        await _loadWaterData();
        if (mounted) {
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(
              content: Text('${quantity.toInt()} ml logged!'),
              backgroundColor: AppColors.waterBlue,
              behavior: SnackBarBehavior.floating,
            ),
          );
        }
      } else {
        final error = jsonDecode(response.body)['error'] ?? 'Failed to log water.';
        if (mounted) {
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(content: Text(error), backgroundColor: AppColors.coralNotice),
          );
        }
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Network error. Check backend connection.')),
        );
      }
    } finally {
      setState(() => _isLogging = false);
    }
  }

  Future<void> _showCustomAmountDialog() async {
    final controller = TextEditingController();
    final notesController = TextEditingController();
    String? qtyError;
    final result = await showDialog<Map<String, dynamic>>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (context, setDialogState) => AlertDialog(
          title: const Text('Log Custom Amount'),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              TextField(
                controller: controller,
                keyboardType: const TextInputType.numberWithOptions(decimal: true),
                decoration: InputDecoration(
                  labelText: 'Amount (ml)',
                  hintText: 'e.g. 350',
                  suffixText: 'ml',
                  errorText: qtyError,
                ),
                autofocus: true,
              ),
              const SizedBox(height: 12),
              TextField(
                controller: notesController,
                decoration: const InputDecoration(
                  labelText: 'Notes (optional)',
                  hintText: 'e.g. After gym',
                ),
              ),
            ],
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(ctx),
              child: const Text('Cancel'),
            ),
            ElevatedButton(
              onPressed: () {
                final qty = double.tryParse(controller.text.trim());
                if (qty == null || qty <= 0) {
                  setDialogState(() => qtyError = 'Enter an amount greater than 0 ml');
                  return;
                }
                if (qty > 5000) {
                  setDialogState(() => qtyError = 'Max 5000 ml per entry');
                  return;
                }
                Navigator.pop(ctx, {'quantity': qty, 'notes': notesController.text.trim()});
              },
              child: const Text('Log'),
            ),
          ],
        ),
      ),
    );
    if (result != null && mounted) {
      await _logWater(result['quantity'] as double, notes: result['notes'] as String?);
    }
  }

  @override
  Widget build(BuildContext context) {
    final progress = (_totalMl / _targetMl).clamp(0.0, 1.0);
    final progressPercent = (progress * 100).toInt();

    return Scaffold(
      appBar: AppBar(
        title: const Row(
          children: [
            Icon(Icons.water_drop_outlined, color: AppColors.waterBlue, size: 22),
            SizedBox(width: 10),
            Text('Water Tracker'),
          ],
        ),
        actions: [
          IconButton(
            icon: const Icon(Icons.refresh_outlined),
            tooltip: 'Refresh',
            onPressed: _loadWaterData,
          ),
        ],
      ),
      body: _isLoading
          ? const Center(child: CircularProgressIndicator())
          : RefreshIndicator(
              onRefresh: _loadWaterData,
              child: SingleChildScrollView(
                physics: const AlwaysScrollableScrollPhysics(),
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    // Progress Card
                    Card(
                      child: Padding(
                        padding: const EdgeInsets.all(20),
                        child: Column(
                          children: [
                            Text(
                              'Today\'s Water Logged',
                              style: Theme.of(context).textTheme.headlineSmall,
                            ),
                            const SizedBox(height: 20),
                            Stack(
                              alignment: Alignment.center,
                              children: [
                                SizedBox(
                                  width: 140,
                                  height: 140,
                                  child: CircularProgressIndicator(
                                    value: progress,
                                    strokeWidth: 12,
                                    backgroundColor: AppColors.borderDecorative,
                                    valueColor: const AlwaysStoppedAnimation<Color>(AppColors.waterBlue),
                                  ),
                                ),
                                Column(
                                  children: [
                                    Text(
                                      '${_totalMl.toInt()}',
                                      style: const TextStyle(
                                        fontSize: 32,
                                        fontWeight: FontWeight.bold,
                                        color: AppColors.waterBlue,
                                      ),
                                    ),
                                    const Text('ml', style: TextStyle(color: AppColors.textSecondary, fontSize: 14)),
                                  ],
                                ),
                              ],
                            ),
                            const SizedBox(height: 16),
                            Text(
                              'Reference: ${_targetMl.toInt()} ml ($progressPercent%)',
                              style: const TextStyle(color: AppColors.textSecondary, fontSize: 13),
                            ),
                            const SizedBox(height: 4),
                            LinearProgressIndicator(
                              value: progress,
                              minHeight: 6,
                              backgroundColor: AppColors.borderDecorative,
                              valueColor: const AlwaysStoppedAnimation<Color>(AppColors.waterBlue),
                              borderRadius: BorderRadius.circular(4),
                            ),
                            const SizedBox(height: 8),
                            const Text(
                              '2500 ml is an illustrative daily reference — not a medical target.',
                              textAlign: TextAlign.center,
                              style: TextStyle(fontSize: 11, color: AppColors.textSecondary),
                            ),
                          ],
                        ),
                      ),
                    ),
                    const SizedBox(height: 16),

                    // Quick Add Buttons
                    Text(
                      'Quick Add',
                      style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.bold),
                    ),
                    const SizedBox(height: 10),
                    if (_errorMessage != null)
                      Container(
                        padding: const EdgeInsets.all(10),
                        margin: const EdgeInsets.only(bottom: 10),
                        decoration: BoxDecoration(
                          color: AppColors.coralNotice.withOpacity(0.1),
                          borderRadius: BorderRadius.circular(8),
                          border: Border.all(color: AppColors.coralNotice.withOpacity(0.3)),
                        ),
                        child: Text(_errorMessage!, style: const TextStyle(color: AppColors.coralNotice, fontSize: 13)),
                      ),
                    Row(
                      children: [
                        _buildQuickAddButton('100 ml', 100),
                        const SizedBox(width: 8),
                        _buildQuickAddButton('250 ml', 250),
                        const SizedBox(width: 8),
                        _buildQuickAddButton('500 ml', 500),
                        const SizedBox(width: 8),
                        _buildQuickAddButton('750 ml', 750),
                      ],
                    ),
                    const SizedBox(height: 10),
                    OutlinedButton.icon(
                      onPressed: _isLogging ? null : _showCustomAmountDialog,
                      icon: const Icon(Icons.edit_outlined, size: 18),
                      label: const Text('Custom Amount'),
                    ),
                    const SizedBox(height: 20),

                    // Today's Log
                    Text(
                      "Today's Entries",
                      style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.bold),
                    ),
                    const SizedBox(height: 10),
                    if (_logs.isEmpty)
                      Container(
                        padding: const EdgeInsets.all(24),
                        alignment: Alignment.center,
                        decoration: BoxDecoration(
                          color: AppColors.surface,
                          borderRadius: BorderRadius.circular(12),
                          border: Border.all(color: AppColors.borderDecorative),
                        ),
                        child: Column(
                          children: [
                            Icon(Icons.water_drop_outlined, size: 36, color: AppColors.textSecondary.withOpacity(0.5)),
                            const SizedBox(height: 8),
                            const Text(
                              'No water logged yet today.',
                              style: TextStyle(color: AppColors.textSecondary, fontWeight: FontWeight.w500),
                            ),
                            const SizedBox(height: 4),
                            const Text(
                              'Tap a Quick Add button to log your first intake.',
                              style: TextStyle(color: AppColors.textSecondary, fontSize: 12),
                              textAlign: TextAlign.center,
                            ),
                          ],
                        ),
                      )
                    else
                      Card(
                        child: ListView.separated(
                          shrinkWrap: true,
                          physics: const NeverScrollableScrollPhysics(),
                          itemCount: _logs.length,
                          separatorBuilder: (_, __) => const Divider(height: 1),
                          itemBuilder: (context, index) {
                            final log = _logs[index];
                            final qty = (log['quantity'] as num).toInt();
                            final timeStr = log['logged_at'] != null
                                ? DateFormat('h:mm a').format(DateTime.parse(log['logged_at']).toLocal())
                                : '';
                            return ListTile(
                              leading: const Icon(Icons.water_drop, color: AppColors.waterBlue, size: 22),
                              title: Text('$qty ml', style: const TextStyle(fontWeight: FontWeight.bold)),
                              subtitle: log['notes'] != null && log['notes'].toString().isNotEmpty
                                  ? Text(log['notes'].toString(), style: const TextStyle(fontSize: 12))
                                  : null,
                              trailing: Text(timeStr, style: const TextStyle(color: AppColors.textSecondary, fontSize: 12)),
                            );
                          },
                        ),
                      ),
                  ],
                ),
              ),
            ),
    );
  }

  Widget _buildQuickAddButton(String label, double amount) {
    return Expanded(
      child: ElevatedButton(
        onPressed: _isLogging ? null : () => _logWater(amount),
        style: ElevatedButton.styleFrom(
          backgroundColor: AppColors.waterBlue,
          minimumSize: const Size(0, 44),
          padding: EdgeInsets.zero,
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
        ),
        child: Text(
          label,
          style: const TextStyle(fontSize: 12, fontWeight: FontWeight.bold, color: Colors.white),
        ),
      ),
    );
  }
}
