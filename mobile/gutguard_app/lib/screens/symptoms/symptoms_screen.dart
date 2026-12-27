import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import '../../core/theme.dart';
import '../../services/api_client.dart';
import '../../widgets/urgent_care_card.dart';

/// GutGuard Mobile — Symptom Journal Screen.
///
/// Self-reported digestive discomfort awareness log. Strictly non-diagnostic.
/// Private to the student — no clinical interpretation or admin access.

class SymptomsScreen extends StatefulWidget {
  final bool isEmbedded;
  const SymptomsScreen({super.key, this.isEmbedded = false});

  @override
  State<SymptomsScreen> createState() => _SymptomsScreenState();
}

class _SymptomsScreenState extends State<SymptomsScreen> {
  bool _isLoading = true;
  bool _isLogging = false;
  List<Map<String, dynamic>> _logs = [];
  String? _errorMessage;

  // Form state
  String? _selectedType;
  int? _selectedSeverity;
  final TextEditingController _notesController = TextEditingController();

  static const List<Map<String, String>> _symptomTypes = [
    {'key': 'bloating', 'label': 'Bloating', 'emoji': '🫧'},
    {'key': 'nausea', 'label': 'Nausea', 'emoji': '😔'},
    {'key': 'stomach_pain', 'label': 'Stomach Pain', 'emoji': '😣'},
    {'key': 'acidity', 'label': 'Acidity', 'emoji': '🌶️'},
    {'key': 'heartburn', 'label': 'Heartburn', 'emoji': '🔥'},
    {'key': 'loss_of_appetite', 'label': 'Loss of Appetite', 'emoji': '🍽️'},
    {'key': 'indigestion', 'label': 'Indigestion', 'emoji': '😕'},
    {'key': 'constipation', 'label': 'Constipation', 'emoji': '⚠️'},
    {'key': 'diarrhea', 'label': 'Diarrhea', 'emoji': '💧'},
    {'key': 'fatigue', 'label': 'Fatigue', 'emoji': '😴'},
    {'key': 'other', 'label': 'Other', 'emoji': '📝'},
  ];

  static const List<String> _severityLabels = ['', 'Mild', 'Moderate', 'Noticeable', 'Strong', 'Severe'];

  @override
  void initState() {
    super.initState();
    _loadLogs();
  }

  @override
  void dispose() {
    _notesController.dispose();
    super.dispose();
  }

  Future<void> _loadLogs() async {
    setState(() {
      _isLoading = true;
      _errorMessage = null;
    });
    try {
      final response = await ApiClient.get('/symptoms?per_page=15');
      if (response.statusCode == 200) {
        final data = jsonDecode(response.body) as Map<String, dynamic>;
        setState(() => _logs = List<Map<String, dynamic>>.from(data['logs'] ?? []));
      } else {
        setState(() => _errorMessage = 'Failed to load symptom logs.');
      }
    } catch (e) {
      setState(() => _errorMessage = 'Network error.');
    } finally {
      setState(() => _isLoading = false);
    }
  }

  Future<void> _logSymptom() async {
    if (_selectedType == null) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Please select a symptom type.')),
      );
      return;
    }
    setState(() => _isLogging = true);
    try {
      final body = <String, dynamic>{
        'symptom_type': _selectedType,
        'notes': _notesController.text.trim(),
      };
      if (_selectedSeverity != null) body['severity'] = _selectedSeverity;

      final response = await ApiClient.post('/symptoms', body: body);
      if (response.statusCode == 201) {
        setState(() {
          _selectedType = null;
          _selectedSeverity = null;
        });
        _notesController.clear();
        await _loadLogs();
        if (mounted) {
          ScaffoldMessenger.of(context).showSnackBar(
            const SnackBar(
              content: Text('Symptom entry logged.'),
              backgroundColor: AppColors.primary,
              behavior: SnackBarBehavior.floating,
            ),
          );
        }
      } else {
        final error = jsonDecode(response.body)['error'] ?? 'Failed to log entry.';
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
      setState(() => _isLogging = false);
    }
  }

  String _getLabelForType(String key) {
    return _symptomTypes.firstWhere((t) => t['key'] == key, orElse: () => {'label': key})['label'] ?? key;
  }

  String _getEmojiForType(String key) {
    return _symptomTypes.firstWhere((t) => t['key'] == key, orElse: () => {'emoji': '📝'})['emoji'] ?? '📝';
  }

  @override
  Widget build(BuildContext context) {
    final bodyContent = _isLoading
        ? const Center(child: CircularProgressIndicator())
        : RefreshIndicator(
            onRefresh: _loadLogs,
            child: SingleChildScrollView(
              physics: const AlwaysScrollableScrollPhysics(),
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                    // Disclaimer banner
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                      decoration: BoxDecoration(
                        color: AppColors.amberAlert.withOpacity(0.08),
                        borderRadius: BorderRadius.circular(10),
                        border: Border.all(color: AppColors.amberAlert.withOpacity(0.3)),
                      ),
                      child: const Text(
                        '⚠️ This is a personal awareness log — not a medical diagnosis. If symptoms are persistent or severe, consult a healthcare professional.',
                        style: TextStyle(fontSize: 12, color: AppColors.amberAlert),
                      ),
                    ),
                    const SizedBox(height: 12),

                    // Static urgent-care information card
                    const UrgentCareCard(),
                    const SizedBox(height: 16),

                    // Log new entry
                    Card(
                      child: Padding(
                        padding: const EdgeInsets.all(16),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text('Log a Symptom', style: Theme.of(context).textTheme.headlineSmall),
                            const SizedBox(height: 14),

                            // Symptom type grid
                            const Text(
                              'Select Symptom Type',
                              style: TextStyle(fontWeight: FontWeight.w600, fontSize: 13, color: AppColors.textSecondary),
                            ),
                            const SizedBox(height: 8),
                            Wrap(
                              spacing: 8,
                              runSpacing: 8,
                              children: _symptomTypes.map((type) {
                                final isSelected = _selectedType == type['key'];
                                return GestureDetector(
                                  onTap: () => setState(() => _selectedType = type['key']),
                                  child: AnimatedContainer(
                                    duration: const Duration(milliseconds: 150),
                                    padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                                    decoration: BoxDecoration(
                                      color: isSelected ? AppColors.surfaceSubtle : AppColors.surface,
                                      borderRadius: BorderRadius.circular(10),
                                      border: Border.all(
                                        color: isSelected ? AppColors.primary : AppColors.borderInteractive,
                                        width: isSelected ? 1.5 : 1,
                                      ),
                                    ),
                                    child: Row(
                                      mainAxisSize: MainAxisSize.min,
                                      children: [
                                        Text(type['emoji']!, style: const TextStyle(fontSize: 16)),
                                        const SizedBox(width: 6),
                                        Text(
                                          type['label']!,
                                          style: TextStyle(
                                            fontSize: 13,
                                            fontWeight: isSelected ? FontWeight.w600 : FontWeight.normal,
                                            color: isSelected ? AppColors.primary : AppColors.textPrimary,
                                          ),
                                        ),
                                      ],
                                    ),
                                  ),
                                );
                              }).toList(),
                            ),
                            const SizedBox(height: 16),

                            // Severity
                            const Text(
                              'Severity (optional)',
                              style: TextStyle(fontWeight: FontWeight.w600, fontSize: 13, color: AppColors.textSecondary),
                            ),
                            const SizedBox(height: 8),
                            Row(
                              children: List.generate(5, (i) {
                                final level = i + 1;
                                final isSelected = _selectedSeverity == level;
                                return Expanded(
                                  child: GestureDetector(
                                    onTap: () => setState(() {
                                      _selectedSeverity = isSelected ? null : level;
                                    }),
                                    child: Container(
                                      margin: EdgeInsets.only(right: i < 4 ? 6 : 0),
                                      padding: const EdgeInsets.symmetric(vertical: 10),
                                      decoration: BoxDecoration(
                                        color: isSelected ? AppColors.amberAlert.withOpacity(0.15) : AppColors.surface,
                                        borderRadius: BorderRadius.circular(8),
                                        border: Border.all(
                                          color: isSelected ? AppColors.amberAlert : AppColors.borderInteractive,
                                          width: isSelected ? 1.5 : 1,
                                        ),
                                      ),
                                      child: Column(
                                        children: [
                                          Text(
                                            '$level',
                                            style: TextStyle(
                                              fontSize: 16,
                                              fontWeight: FontWeight.bold,
                                              color: isSelected ? AppColors.amberAlert : AppColors.textSecondary,
                                            ),
                                          ),
                                          Text(
                                            _severityLabels[level],
                                            style: const TextStyle(fontSize: 9, color: AppColors.textSecondary),
                                            textAlign: TextAlign.center,
                                          ),
                                        ],
                                      ),
                                    ),
                                  ),
                                );
                              }),
                            ),
                            const SizedBox(height: 14),

                            // Notes
                            TextField(
                              controller: _notesController,
                              maxLines: 2,
                              maxLength: 300,
                              decoration: const InputDecoration(
                                labelText: 'Notes (optional)',
                                hintText: 'When did it start? After which meal?',
                              ),
                            ),
                            const SizedBox(height: 14),

                            ElevatedButton.icon(
                              onPressed: _isLogging ? null : _logSymptom,
                              icon: _isLogging
                                  ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                                  : const Icon(Icons.save_outlined),
                              label: Text(_isLogging ? 'Saving...' : 'Save Entry'),
                            ),
                          ],
                        ),
                      ),
                    ),
                    const SizedBox(height: 20),

                    // Recent logs
                    Text(
                      'Recent Entries',
                      style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.bold),
                    ),
                    const SizedBox(height: 10),
                    if (_errorMessage != null)
                      Text(_errorMessage!, style: const TextStyle(color: AppColors.coralNotice, fontSize: 13)),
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
                            Icon(Icons.healing_outlined, size: 36, color: AppColors.textSecondary.withOpacity(0.5)),
                            const SizedBox(height: 8),
                            const Text('No symptom entries yet.', style: TextStyle(color: AppColors.textSecondary)),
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
                            final type = log['symptom_type'] as String? ?? '';
                            final severity = log['severity'] as int?;
                            final notes = log['notes'] as String? ?? '';
                            final loggedAt = log['logged_at'] != null
                                ? DateFormat('d MMM, h:mm a').format(DateTime.parse(log['logged_at']).toLocal())
                                : '';
                            return ListTile(
                              leading: Text(
                                _getEmojiForType(type),
                                style: const TextStyle(fontSize: 24),
                              ),
                              title: Text(
                                _getLabelForType(type),
                                style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 14),
                              ),
                              subtitle: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  if (severity != null)
                                    Text(
                                      'Severity: ${_severityLabels[severity]}',
                                      style: const TextStyle(fontSize: 12, color: AppColors.amberAlert),
                                    ),
                                  if (notes.isNotEmpty)
                                    Text(notes, style: const TextStyle(fontSize: 12), maxLines: 1, overflow: TextOverflow.ellipsis),
                                ],
                              ),
                              trailing: Text(loggedAt, style: const TextStyle(fontSize: 11, color: AppColors.textSecondary)),
                            );
                          },
                        ),
                      ),
                  ],
                ),
              ),
            );

    if (widget.isEmbedded) {
      return bodyContent;
    }

    return Scaffold(
      appBar: AppBar(
        title: const Row(
          children: [
            Icon(Icons.healing_outlined, color: AppColors.amberAlert, size: 22),
            SizedBox(width: 10),
            Text('Symptom Journal'),
          ],
        ),
        actions: [
          IconButton(icon: const Icon(Icons.refresh_outlined), onPressed: _loadLogs),
        ],
      ),
      body: bodyContent,
    );
  }
}
