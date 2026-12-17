import 'package:flutter/material.dart';

import '../services/api_service.dart';
import '../utils/url_utils.dart';
import '../widgets/skill_section.dart';

class ResultPage extends StatefulWidget {
  final Map<String, dynamic> result;

  const ResultPage({super.key, required this.result});

  @override
  State<ResultPage> createState() => _ResultPageState();
}

class _ResultPageState extends State<ResultPage> {
  String? _advice;
  bool _adviceLoading = true;
  String? _adviceError;

  Map<String, dynamic> get _result => widget.result;

  @override
  void initState() {
    super.initState();
    _loadAdvice();
  }

  List<String> _skillNames(List<dynamic> skills) {
    return skills
        .map((skill) => skill is Map ? skill['jd_requirement'] : skill)
        .whereType<String>()
        .toList();
  }

  Future<void> _loadAdvice() async {
    setState(() {
      _adviceLoading = true;
      _adviceError = null;
    });

    final job = _result['job'] as Map<String, dynamic>? ?? {};
    try {
      final advice = await getAdvice(
        jobTitle: (job['job_title'] ?? '').toString(),
        matchedSkills: _skillNames(
          _result['matched_skills'] as List<dynamic>? ?? const [],
        ),
        missingSkills: _skillNames(
          _result['missing_skills'] as List<dynamic>? ?? const [],
        ),
      );
      if (!mounted) return;
      setState(() {
        _advice = advice;
        _adviceLoading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _adviceError = e.toString();
        _adviceLoading = false;
      });
    }
  }

  Color _rateColor(double rate, ColorScheme cs) {
    if (rate >= 0.7) return Colors.green;
    if (rate >= 0.4) return Colors.orange;
    return cs.error;
  }

  Widget _buildAdviceCard(ThemeData theme) {
    final Widget body;
    if (_adviceLoading) {
      body = const Row(
        children: [
          SizedBox(
            width: 20,
            height: 20,
            child: CircularProgressIndicator(strokeWidth: 2),
          ),
          SizedBox(width: 12),
          Text('Generating advice...'),
        ],
      );
    } else if (_adviceError != null) {
      body = Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text('Could not load advice.', style: theme.textTheme.bodyMedium),
          const SizedBox(height: 4),
          Text(
            _adviceError!,
            style: theme.textTheme.bodySmall,
            maxLines: 2,
            overflow: TextOverflow.ellipsis,
          ),
          TextButton.icon(
            onPressed: _loadAdvice,
            icon: const Icon(Icons.refresh, size: 18),
            label: const Text('Retry'),
          ),
        ],
      );
    } else if (_advice == null) {
      body = Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text('Advice unavailable right now.'),
          TextButton.icon(
            onPressed: _loadAdvice,
            icon: const Icon(Icons.refresh, size: 18),
            label: const Text('Retry'),
          ),
        ],
      );
    } else {
      body = Text(_advice!);
    }

    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Icon(Icons.auto_awesome, color: theme.colorScheme.primary),
                const SizedBox(width: 8),
                Text('Career advice', style: theme.textTheme.titleMedium),
              ],
            ),
            const SizedBox(height: 12),
            body,
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final job = _result['job'] as Map<String, dynamic>? ?? {};
    final matched = _result['matched_skills'] as List<dynamic>? ?? const [];
    final missing = _result['missing_skills'] as List<dynamic>? ?? const [];
    final rate = (_result['match_rate'] as num?)?.toDouble();

    return Scaffold(
      appBar: AppBar(title: const Text('Match Result')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Row(
                children: [
                  SizedBox(
                    width: 96,
                    height: 96,
                    child: Stack(
                      fit: StackFit.expand,
                      children: [
                        CircularProgressIndicator(
                          value: rate ?? 0,
                          strokeWidth: 8,
                          backgroundColor:
                              theme.colorScheme.surfaceContainerHighest,
                          color: _rateColor(rate ?? 0, theme.colorScheme),
                        ),
                        Center(
                          child: Text(
                            rate == null ? 'N/A' : '${(rate * 100).round()}%',
                            style: theme.textTheme.titleLarge,
                          ),
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(width: 16),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          job['job_title'] ?? '',
                          style: theme.textTheme.titleLarge,
                        ),
                        Text(job['company'] ?? ''),
                        const SizedBox(height: 8),
                        Text(
                          '${matched.length} matched · '
                          '${missing.length} missing',
                        ),
                        if ((job['source_url'] ?? '').toString().isNotEmpty)
                          TextButton.icon(
                            onPressed: () => openJobUrl(
                              context,
                              job['source_url'] as String?,
                            ),
                            icon: const Icon(Icons.open_in_new, size: 18),
                            label: const Text('View job posting'),
                          ),
                      ],
                    ),
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 16),
          _buildAdviceCard(theme),
          const SizedBox(height: 16),
          SkillSection(
            title: 'Matched skills',
            icon: Icons.check_circle,
            color: Colors.green,
            skills: matched,
            evidenceKey: 'matched_by_resume',
            scoreKey: 'similarity',
          ),
          const SizedBox(height: 8),
          SkillSection(
            title: 'Missing skills',
            icon: Icons.cancel,
            color: theme.colorScheme.error,
            skills: missing,
            evidenceKey: 'closest_match_attempt',
            scoreKey: 'best_score',
          ),
        ],
      ),
    );
  }
}
