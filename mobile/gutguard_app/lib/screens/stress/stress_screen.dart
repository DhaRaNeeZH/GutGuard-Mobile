import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import '../../core/theme.dart';
import '../../services/api_client.dart';

/// GutGuard Mobile — Stress Journal Screen.
///
/// Private self-reporting diary for academic and personal stress awareness.
/// Supports viewing chronological history, logging new entries, editing, and deleting.
/// No admin access. No predictive or clinical interpretation.

class StressScreen extends StatefulWidget {
  final bool isEmbedded;
  const StressScreen({super.key, this.isEmbedded = false});

  @override
  State<StressScreen> createState() => _StressScreenState();
}

class _StressScreenState extends State<StressScreen> {
  bool _isLoading = true;
  bool _isLogging = false;
  List<Map<String, dynamic>> _entries = [];
  String? _errorMessage;

  // Form state
  int _selectedLevel = 3;
  final Set<String> _selectedTags = {};
  final TextEditingController _noteController = TextEditingController();

  static const List<String> _availableTags = [
    'academic',
    'exams',
    'personal',
    'sleep',
    'financial',
    'workload',
    'other',
  ];

  static const List<String> _levelLabels = [
    '',
    'Very Low',
    'Low',
    'Moderate',
    'High',
    'Very High',
  ];

  static const List<Color> _levelColors = [
    Colors.transparent,
    Color(0xFF2D6A4F), // 1 - Very Low (green)
    Color(0xFF52B788), // 2 - Low (light green)
    Color(0xFFB45309), // 3 - Moderate (amber)
    Color(0xFFBE4A09), // 4 - High (orange-red)
    Color(0xFFBE123C), // 5 - Very High (red)
  ];

  @override
  void initState() {
    super.initState();
    _loadEntries();
  }

  @override
  void dispose() {
    _noteController.dispose();
    super.dispose();
  }

  Future<void> _loadEntries() async {
    setState(() {
      _isLoading = true;
      _errorMessage = null;
    });
    try {
      final response = await ApiClient.get('/stress?per_page=50');
      if (response.statusCode == 200) {
        final data = jsonDecode(response.body) as Map<String, dynamic>;
        setState(() {
          _entries = List<Map<String, dynamic>>.from(data['entries'] ?? []);
        });
      } else {
        setState(() => _errorMessage = 'Failed to load stress entries.');
      }
    } catch (e) {
      setState(() => _errorMessage = 'Network error. Please ensure the backend is running.');
    } finally {
      setState(() => _isLoading = false);
    }
  }

  Future<void> _logStress() async {
    setState(() => _isLogging = true);
    try {
      final response = await ApiClient.post('/stress', body: {
        'level': _selectedLevel,
        'tags': _selectedTags.toList(),
        'note': _noteController.text.trim(),
      });
      if (response.statusCode == 201) {
        _noteController.clear();
        setState(() => _selectedTags.clear());
        await _loadEntries();
        if (mounted) {
          ScaffoldMessenger.of(context).showSnackBar(
            const SnackBar(
              content: Text('Stress entry logged successfully.'),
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
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Network error.')),
        );
      }
    } finally {
      setState(() => _isLogging = false);
    }
  }

  Future<void> _confirmDelete(Map<String, dynamic> entry) async {
    final entryId = entry['id'];
    final level = entry['level'] as int? ?? 0;
    final levelLabel = level > 0 && level < _levelLabels.length ? _levelLabels[level] : '';

    final confirm = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Delete Stress Entry'),
        content: Text(
          'Are you sure you want to delete this $levelLabel stress record? This action cannot be undone.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(ctx, false),
            child: const Text('Cancel'),
          ),
          ElevatedButton(
            style: ElevatedButton.styleFrom(
              backgroundColor: AppColors.coralNotice,
              minimumSize: const Size(90, 40),
            ),
            onPressed: () => Navigator.pop(ctx, true),
            child: const Text('Delete'),
          ),
        ],
      ),
    );

    if (confirm == true) {
      try {
        final response = await ApiClient.delete('/stress/$entryId');
        if (response.statusCode == 200) {
          await _loadEntries();
          if (mounted) {
            ScaffoldMessenger.of(context).showSnackBar(
              const SnackBar(
                content: Text('Stress entry deleted.'),
                backgroundColor: AppColors.textPrimary,
                behavior: SnackBarBehavior.floating,
              ),
            );
          }
        } else {
          final err = jsonDecode(response.body)['error'] ?? 'Failed to delete entry.';
          if (mounted) {
            ScaffoldMessenger.of(context).showSnackBar(
              SnackBar(content: Text(err), backgroundColor: AppColors.coralNotice),
            );
          }
        }
      } catch (_) {
        if (mounted) {
          ScaffoldMessenger.of(context).showSnackBar(
            const SnackBar(content: Text('Network error deleting entry.')),
          );
        }
      }
    }
  }

  Future<void> _showEditDialog(Map<String, dynamic> entry) async {
    final entryId = entry['id'];
    int editLevel = entry['level'] as int? ?? 3;
    final Set<String> editTags = Set<String>.from(entry['tags'] ?? []);
    final TextEditingController editNoteController = TextEditingController(text: entry['note'] ?? '');
    bool isSaving = false;

    await showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
      ),
      builder: (ctx) {
        return StatefulBuilder(
          builder: (context, setModalState) {
            return Padding(
              padding: EdgeInsets.only(
                left: 20,
                right: 20,
                top: 20,
                bottom: MediaQuery.of(context).viewInsets.bottom + 20,
              ),
              child: SingleChildScrollView(
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        const Text(
                          'Edit Stress Entry',
                          style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold),
                        ),
                        IconButton(
                          icon: const Icon(Icons.close),
                          onPressed: () => Navigator.pop(ctx),
                        ),
                      ],
                    ),
                    const SizedBox(height: 12),

                    // Level selector
                    Text(
                      'Stress Level: ${_levelLabels[editLevel]}',
                      style: TextStyle(
                        fontWeight: FontWeight.w600,
                        fontSize: 14,
                        color: _levelColors[editLevel],
                      ),
                    ),
                    const SizedBox(height: 8),
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceEvenly,
                      children: List.generate(5, (i) {
                        final lvl = i + 1;
                        final isSel = lvl == editLevel;
                        return GestureDetector(
                          onTap: () => setModalState(() => editLevel = lvl),
                          child: AnimatedContainer(
                            duration: const Duration(milliseconds: 150),
                            width: 50,
                            height: 50,
                            decoration: BoxDecoration(
                              color: isSel ? _levelColors[lvl] : AppColors.surface,
                              borderRadius: BorderRadius.circular(12),
                              border: Border.all(
                                color: isSel ? _levelColors[lvl] : AppColors.borderInteractive,
                                width: isSel ? 2 : 1,
                              ),
                            ),
                            child: Center(
                              child: Text(
                                '$lvl',
                                style: TextStyle(
                                  fontSize: 18,
                                  fontWeight: FontWeight.bold,
                                  color: isSel ? Colors.white : AppColors.textSecondary,
                                ),
                              ),
                            ),
                          ),
                        );
                      }),
                    ),
                    const SizedBox(height: 16),

                    // Tags
                    const Text(
                      'Context Tags',
                      style: TextStyle(fontWeight: FontWeight.w600, fontSize: 13, color: AppColors.textSecondary),
                    ),
                    const SizedBox(height: 8),
                    Wrap(
                      spacing: 8,
                      runSpacing: 6,
                      children: _availableTags.map((tag) {
                        final isSel = editTags.contains(tag);
                        return FilterChip(
                          label: Text(tag),
                          selected: isSel,
                          onSelected: (val) {
                            setModalState(() {
                              if (val) {
                                editTags.add(tag);
                              } else {
                                editTags.remove(tag);
                              }
                            });
                          },
                          selectedColor: AppColors.surfaceSubtle,
                          checkmarkColor: AppColors.primary,
                          labelStyle: TextStyle(
                            fontSize: 12,
                            color: isSel ? AppColors.primary : AppColors.textSecondary,
                          ),
                        );
                      }).toList(),
                    ),
                    const SizedBox(height: 14),

                    // Note
                    TextField(
                      controller: editNoteController,
                      maxLines: 2,
                      maxLength: 300,
                      decoration: const InputDecoration(
                        labelText: 'Personal note',
                        hintText: 'What was happening?',
                      ),
                    ),
                    const SizedBox(height: 16),

                    // Submit
                    SizedBox(
                      width: double.infinity,
                      child: ElevatedButton.icon(
                        onPressed: isSaving
                            ? null
                            : () async {
                                setModalState(() => isSaving = true);
                                try {
                                  final response = await ApiClient.put(
                                    '/stress/$entryId',
                                    body: {
                                      'level': editLevel,
                                      'tags': editTags.toList(),
                                      'note': editNoteController.text.trim(),
                                    },
                                  );
                                  if (response.statusCode == 200) {
                                    if (mounted) Navigator.pop(ctx);
                                    await _loadEntries();
                                    if (mounted) {
                                      ScaffoldMessenger.of(context).showSnackBar(
                                        const SnackBar(
                                          content: Text('Stress entry updated.'),
                                          backgroundColor: AppColors.primary,
                                          behavior: SnackBarBehavior.floating,
                                        ),
                                      );
                                    }
                                  } else {
                                    final err = jsonDecode(response.body)['error'] ?? 'Update failed.';
                                    if (mounted) {
                                      ScaffoldMessenger.of(context).showSnackBar(
                                        SnackBar(content: Text(err), backgroundColor: AppColors.coralNotice),
                                      );
                                    }
                                  }
                                } catch (_) {
                                  if (mounted) {
                                    ScaffoldMessenger.of(context).showSnackBar(
                                      const SnackBar(content: Text('Network error updating entry.')),
                                    );
                                  }
                                } finally {
                                  setModalState(() => isSaving = false);
                                }
                              },
                        icon: isSaving
                            ? const SizedBox(
                                width: 16,
                                height: 16,
                                child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white),
                              )
                            : const Icon(Icons.check),
                        label: Text(isSaving ? 'Saving...' : 'Save Changes'),
                      ),
                    ),
                  ],
                ),
              ),
            );
          },
        );
      },
    );
    editNoteController.dispose();
  }

  Widget _buildBody() {
    if (_isLoading) {
      return const Center(child: CircularProgressIndicator());
    }

    return RefreshIndicator(
      onRefresh: _loadEntries,
      child: SingleChildScrollView(
        physics: const AlwaysScrollableScrollPhysics(),
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            // Privacy notice
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
              decoration: BoxDecoration(
                color: AppColors.surfaceSubtle,
                borderRadius: BorderRadius.circular(10),
                border: Border.all(color: AppColors.primaryLight.withOpacity(0.3)),
              ),
              child: const Row(
                children: [
                  Icon(Icons.lock_outline, size: 16, color: AppColors.primary),
                  SizedBox(width: 8),
                  Expanded(
                    child: Text(
                      'Private Diary — Only you can see and manage these entries.',
                      style: TextStyle(fontSize: 12, color: AppColors.primary, fontWeight: FontWeight.w500),
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 16),

            // Log new entry card
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        const Icon(Icons.add_circle_outline, color: AppColors.primary, size: 20),
                        const SizedBox(width: 8),
                        Text(
                          'Log Stress Level',
                          style: Theme.of(context).textTheme.headlineSmall,
                        ),
                      ],
                    ),
                    const SizedBox(height: 14),

                    // Level selector
                    Text(
                      'How are you feeling right now? — ${_levelLabels[_selectedLevel]}',
                      style: TextStyle(
                        fontWeight: FontWeight.w600,
                        fontSize: 14,
                        color: _levelColors[_selectedLevel],
                      ),
                    ),
                    const SizedBox(height: 8),
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceEvenly,
                      children: List.generate(5, (i) {
                        final level = i + 1;
                        final isSelected = level == _selectedLevel;
                        return GestureDetector(
                          onTap: () => setState(() => _selectedLevel = level),
                          child: AnimatedContainer(
                            duration: const Duration(milliseconds: 150),
                            width: 52,
                            height: 52,
                            decoration: BoxDecoration(
                              color: isSelected ? _levelColors[level] : AppColors.surface,
                              borderRadius: BorderRadius.circular(12),
                              border: Border.all(
                                color: isSelected ? _levelColors[level] : AppColors.borderInteractive,
                                width: isSelected ? 2 : 1,
                              ),
                            ),
                            child: Center(
                              child: Text(
                                '$level',
                                style: TextStyle(
                                  fontSize: 20,
                                  fontWeight: FontWeight.bold,
                                  color: isSelected ? Colors.white : AppColors.textSecondary,
                                ),
                              ),
                            ),
                          ),
                        );
                      }),
                    ),
                    const SizedBox(height: 4),
                    const Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Text('1 - Very Low', style: TextStyle(fontSize: 10, color: AppColors.textSecondary)),
                        Text('5 - Very High', style: TextStyle(fontSize: 10, color: AppColors.textSecondary)),
                      ],
                    ),
                    const SizedBox(height: 16),

                    // Tags
                    const Text(
                      'Context Tags (optional)',
                      style: TextStyle(fontWeight: FontWeight.w600, fontSize: 13, color: AppColors.textSecondary),
                    ),
                    const SizedBox(height: 8),
                    Wrap(
                      spacing: 8,
                      runSpacing: 6,
                      children: _availableTags.map((tag) {
                        final isSelected = _selectedTags.contains(tag);
                        return FilterChip(
                          label: Text(tag),
                          selected: isSelected,
                          onSelected: (val) {
                            setState(() {
                              if (val) {
                                _selectedTags.add(tag);
                              } else {
                                _selectedTags.remove(tag);
                              }
                            });
                          },
                          selectedColor: AppColors.surfaceSubtle,
                          checkmarkColor: AppColors.primary,
                          labelStyle: TextStyle(
                            fontSize: 12,
                            color: isSelected ? AppColors.primary : AppColors.textSecondary,
                          ),
                        );
                      }).toList(),
                    ),
                    const SizedBox(height: 14),

                    // Note
                    TextField(
                      controller: _noteController,
                      maxLines: 2,
                      maxLength: 300,
                      decoration: const InputDecoration(
                        labelText: 'Personal reflection note (optional)',
                        hintText: 'e.g. Preparing for exams, busy project schedule...',
                      ),
                    ),
                    const SizedBox(height: 14),

                    ElevatedButton.icon(
                      onPressed: _isLogging ? null : _logStress,
                      icon: _isLogging
                          ? const SizedBox(
                              width: 16,
                              height: 16,
                              child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white),
                            )
                          : const Icon(Icons.save_outlined),
                      label: Text(_isLogging ? 'Saving...' : 'Log Stress Entry'),
                    ),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 24),

            // Entries section header
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Row(
                  children: [
                    const Icon(Icons.history_outlined, size: 20, color: AppColors.textPrimary),
                    const SizedBox(width: 8),
                    Text(
                      'Stress History',
                      style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.bold),
                    ),
                  ],
                ),
                Text(
                  '${_entries.length} recorded',
                  style: const TextStyle(fontSize: 12, color: AppColors.textSecondary, fontWeight: FontWeight.w500),
                ),
              ],
            ),
            const SizedBox(height: 12),

            if (_errorMessage != null)
              Container(
                padding: const EdgeInsets.all(12),
                margin: const EdgeInsets.only(bottom: 12),
                decoration: BoxDecoration(
                  color: const Color(0xFFFFF1F2),
                  borderRadius: BorderRadius.circular(8),
                ),
                child: Text(_errorMessage!, style: const TextStyle(color: AppColors.coralNotice, fontSize: 13)),
              ),

            if (_entries.isEmpty)
              Container(
                padding: const EdgeInsets.all(28),
                alignment: Alignment.center,
                decoration: BoxDecoration(
                  color: AppColors.surface,
                  borderRadius: BorderRadius.circular(12),
                  border: Border.all(color: AppColors.borderDecorative),
                ),
                child: Column(
                  children: [
                    Icon(Icons.psychology_outlined, size: 40, color: AppColors.textSecondary.withOpacity(0.5)),
                    const SizedBox(height: 10),
                    const Text(
                      'No stress entries recorded yet.',
                      style: TextStyle(fontWeight: FontWeight.bold, color: AppColors.textPrimary),
                    ),
                    const SizedBox(height: 4),
                    const Text(
                      'Log your first entry above to start tracking stress awareness.',
                      style: TextStyle(fontSize: 12, color: AppColors.textSecondary),
                      textAlign: TextAlign.center,
                    ),
                  ],
                ),
              )
            else
              ListView.separated(
                shrinkWrap: true,
                physics: const NeverScrollableScrollPhysics(),
                itemCount: _entries.length,
                separatorBuilder: (_, __) => const SizedBox(height: 10),
                itemBuilder: (context, index) {
                  final entry = _entries[index];
                  final level = entry['level'] as int? ?? 0;
                  final tags = List<String>.from(entry['tags'] ?? []);
                  final note = entry['note'] as String? ?? '';
                  final dateFormatted = entry['logged_at'] != null
                      ? DateFormat('EEE, d MMM yyyy • h:mm a').format(DateTime.parse(entry['logged_at']).toLocal())
                      : 'Unknown Date';

                  final levelColor = level > 0 && level < _levelColors.length ? _levelColors[level] : AppColors.primary;
                  final levelLabel = level > 0 && level < _levelLabels.length ? _levelLabels[level] : 'Level $level';

                  return Card(
                    elevation: 0,
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(12),
                      side: BorderSide(color: AppColors.borderDecorative),
                    ),
                    child: Padding(
                      padding: const EdgeInsets.all(14),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          // Top row: Level Badge, Date, Edit & Delete buttons
                          Row(
                            children: [
                              Container(
                                padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                                decoration: BoxDecoration(
                                  color: levelColor.withOpacity(0.12),
                                  borderRadius: BorderRadius.circular(8),
                                  border: Border.all(color: levelColor.withOpacity(0.35)),
                                ),
                                child: Row(
                                  mainAxisSize: MainAxisSize.min,
                                  children: [
                                    Icon(Icons.psychology_outlined, size: 14, color: levelColor),
                                    const SizedBox(width: 4),
                                    Text(
                                      '$level - $levelLabel',
                                      style: TextStyle(
                                        fontSize: 12,
                                        fontWeight: FontWeight.bold,
                                        color: levelColor,
                                      ),
                                    ),
                                  ],
                                ),
                              ),
                              const Spacer(),
                              IconButton(
                                icon: const Icon(Icons.edit_outlined, size: 18),
                                color: AppColors.textSecondary,
                                tooltip: 'Edit',
                                constraints: const BoxConstraints(),
                                padding: const EdgeInsets.all(6),
                                onPressed: () => _showEditDialog(entry),
                              ),
                              const SizedBox(width: 4),
                              IconButton(
                                icon: const Icon(Icons.delete_outline, size: 18),
                                color: AppColors.coralNotice,
                                tooltip: 'Delete',
                                constraints: const BoxConstraints(),
                                padding: const EdgeInsets.all(6),
                                onPressed: () => _confirmDelete(entry),
                              ),
                            ],
                          ),
                          const SizedBox(height: 8),

                          // Timestamp
                          Row(
                            children: [
                              const Icon(Icons.access_time_outlined, size: 13, color: AppColors.textSecondary),
                              const SizedBox(width: 4),
                              Text(
                                dateFormatted,
                                style: const TextStyle(fontSize: 12, color: AppColors.textSecondary),
                              ),
                            ],
                          ),

                          // Tags
                          if (tags.isNotEmpty) ...[
                            const SizedBox(height: 8),
                            Wrap(
                              spacing: 6,
                              runSpacing: 4,
                              children: tags.map((t) {
                                return Container(
                                  padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                                  decoration: BoxDecoration(
                                    color: AppColors.surfaceSubtle,
                                    borderRadius: BorderRadius.circular(6),
                                  ),
                                  child: Text(
                                    '#$t',
                                    style: const TextStyle(
                                      fontSize: 11,
                                      fontWeight: FontWeight.w500,
                                      color: AppColors.primary,
                                    ),
                                  ),
                                );
                              }).toList(),
                            ),
                          ],

                          // Note
                          if (note.isNotEmpty) ...[
                            const SizedBox(height: 8),
                            Container(
                              width: double.infinity,
                              padding: const EdgeInsets.all(10),
                              decoration: BoxDecoration(
                                color: AppColors.surfaceSubtle,
                                borderRadius: BorderRadius.circular(8),
                              ),
                              child: Text(
                                note,
                                style: const TextStyle(fontSize: 13, color: AppColors.textPrimary, height: 1.3),
                              ),
                            ),
                          ],
                        ],
                      ),
                    ),
                  );
                },
              ),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    if (widget.isEmbedded) {
      return _buildBody();
    }

    return Scaffold(
      appBar: AppBar(
        title: const Row(
          children: [
            Icon(Icons.psychology_outlined, color: AppColors.amberAlert, size: 22),
            SizedBox(width: 10),
            Text('Stress Journal'),
          ],
        ),
        actions: [
          IconButton(
            icon: const Icon(Icons.refresh_outlined),
            tooltip: 'Refresh',
            onPressed: _loadEntries,
          ),
        ],
      ),
      body: _buildBody(),
    );
  }
}
