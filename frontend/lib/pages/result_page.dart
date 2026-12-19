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
  late Future<String?> _adviceFuture;
  late Future<Map<String, dynamic>> _learningPathFuture;

  Map<String, dynamic> get _result => widget.result;

  @override
  void initState() {
    super.initState();
    _adviceFuture = _fetchAdvice();
    _learningPathFuture = _fetchLearningPath();
  }

  List<String> _skillNames(List<dynamic> skills) {
    return skills
        .map((skill) => skill is Map ? skill['jd_requirement'] : skill)
        .whereType<String>()
        .toList();
  }

  List<String> get _matchedNames =>
      _skillNames(_result['matched_skills'] as List<dynamic>? ?? const []);

  List<String> get _missingNames =>
      _skillNames(_result['missing_skills'] as List<dynamic>? ?? const []);

  int get _jobId {
    final job = _result['job'] as Map<String, dynamic>? ?? {};
    return (job['job_id'] as num?)?.toInt() ?? 0;
  }

  Future<String?> _fetchAdvice() {
    final job = _result['job'] as Map<String, dynamic>? ?? {};
    return getAdvice(
      jobTitle: (job['job_title'] ?? '').toString(),
      matchedSkills: _matchedNames,
      missingSkills: _missingNames,
    );
  }

  Future<Map<String, dynamic>> _fetchLearningPath() {
    return getLearningPath(jobId: _jobId, missingSkills: _missingNames);
  }

  void _retryAdvice() {
    setState(() => _adviceFuture = _fetchAdvice());
  }

  void _retryLearningPath() {
    setState(() => _learningPathFuture = _fetchLearningPath());
  }

  Color _rateColor(double rate, ColorScheme cs) {
    if (rate >= 0.7) return Colors.green;
    if (rate >= 0.4) return Colors.orange;
    return cs.error;
  }

  Widget _sectionCard(
    ThemeData theme,
    String title,
    IconData icon,
    Widget child,
  ) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Icon(icon, color: theme.colorScheme.primary),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(title, style: theme.textTheme.titleMedium),
                ),
              ],
            ),
            const SizedBox(height: 12),
            child,
          ],
        ),
      ),
    );
  }

  Widget _loadingBody() {
    return const Row(
      children: [
        SizedBox(
          width: 20,
          height: 20,
          child: CircularProgressIndicator(strokeWidth: 2),
        ),
        SizedBox(width: 12),
        Text('Loading...'),
      ],
    );
  }

  Widget _errorBody(VoidCallback retry) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text('Unable to load'),
        TextButton.icon(
          onPressed: retry,
          icon: const Icon(Icons.refresh, size: 18),
          label: const Text('Retry'),
        ),
      ],
    );
  }

  Widget _buildAdviceSection(ThemeData theme) {
    return FutureBuilder<String?>(
      future: _adviceFuture,
      builder: (context, snapshot) {
        final Widget body;
        if (snapshot.connectionState == ConnectionState.waiting) {
          body = _loadingBody();
        } else if (snapshot.hasError ||
            snapshot.data == null ||
            snapshot.data!.trim().isEmpty) {
          body = _errorBody(_retryAdvice);
        } else {
          body = Text(snapshot.data!);
        }
        return _sectionCard(theme, 'AI Analysis', Icons.auto_awesome, body);
      },
    );
  }

  Map<String, dynamic> _asMap(dynamic value) {
    return value is Map ? Map<String, dynamic>.from(value) : const {};
  }

  List<dynamic> _asList(dynamic value) {
    return value is List ? value : const [];
  }

  Widget _repoTile(BuildContext context, Map<String, dynamic> repo) {
    final name = repo['name']?.toString() ?? '';
    final url = repo['url']?.toString();
    final stars = repo['stars'] ?? 0;
    return ListTile(
      contentPadding: EdgeInsets.zero,
      dense: true,
      leading: const Icon(Icons.folder_outlined),
      title: Text(name),
      subtitle: Text('$stars stars'),
      trailing: IconButton(
        tooltip: 'Open repository',
        icon: const Icon(Icons.open_in_new, size: 18),
        onPressed: () => openExternalUrl(context, url),
      ),
      onTap: () => openExternalUrl(context, url),
    );
  }

  Widget _subHeading(ThemeData theme, String title, IconData icon) {
    return Row(
      children: [
        Icon(icon, size: 18, color: theme.colorScheme.primary),
        const SizedBox(width: 8),
        Expanded(
          child: Text(
            title,
            style: theme.textTheme.titleSmall?.copyWith(
              fontWeight: FontWeight.w600,
            ),
          ),
        ),
      ],
    );
  }

  Widget _buildLearningPathSection(ThemeData theme) {
    return FutureBuilder<Map<String, dynamic>>(
      future: _learningPathFuture,
      builder: (context, snapshot) {
        if (snapshot.connectionState == ConnectionState.waiting) {
          return _sectionCard(
            theme,
            'Learning Path',
            Icons.route,
            _loadingBody(),
          );
        }
        if (snapshot.hasError || snapshot.data == null) {
          return _sectionCard(
            theme,
            'Learning Path',
            Icons.route,
            _errorBody(_retryLearningPath),
          );
        }

        final data = snapshot.data!;
        final path = _asList(data['path']);
        final crossSkill = _asList(data['cross_skill']);
        final noResource = _asList(data['no_resource']);
        final children = <Widget>[];

        // Hide skills without repos; No resources available already lists them.
        final pathWithRepos = path
            .map((entry) => _asMap(entry))
            .where((item) => _asList(item['repos']).isNotEmpty)
            .toList();

        if (crossSkill.isNotEmpty) {
          children.add(
            ExpansionTile(
              key: const PageStorageKey('cross-skill'),
              initiallyExpanded: true,
              tilePadding: EdgeInsets.zero,
              childrenPadding: EdgeInsets.zero,
              leading: Icon(
                Icons.auto_awesome_mosaic,
                size: 18,
                color: theme.colorScheme.primary,
              ),
              title: Text(
                'Covers Multiple Gaps',
                style: theme.textTheme.titleSmall?.copyWith(
                  fontWeight: FontWeight.w600,
                ),
              ),
              children: crossSkill
                  .map((repo) => _repoTile(context, _asMap(repo)))
                  .toList(),
            ),
          );
        }

        if (crossSkill.isNotEmpty && pathWithRepos.isNotEmpty) {
          children.add(const Divider(height: 24));
        }

        if (pathWithRepos.isNotEmpty) {
          children.add(
            _subHeading(theme, 'Individual Skills', Icons.school_outlined),
          );
          children.add(const SizedBox(height: 4));
          for (final item in pathWithRepos) {
            children.add(
              ExpansionTile(
                key: PageStorageKey('skill-${item['skill']}'),
                initiallyExpanded: true,
                tilePadding: EdgeInsets.zero,
                childrenPadding: EdgeInsets.zero,
                title: Text(
                  item['skill']?.toString() ?? '',
                  style: theme.textTheme.titleMedium,
                ),
                children: _asList(item['repos'])
                    .map((repo) => _repoTile(context, _asMap(repo)))
                    .toList(),
              ),
            );
          }
        }

        if ((crossSkill.isNotEmpty || pathWithRepos.isNotEmpty) &&
            noResource.isNotEmpty) {
          children.add(const Divider(height: 24));
        }

        if (noResource.isNotEmpty) {
          children.add(
            _subHeading(theme, 'No resources available', Icons.info_outline),
          );
          children.add(const SizedBox(height: 4));
          children.addAll(
            noResource.map(
              (skill) => Padding(
                padding: const EdgeInsets.symmetric(vertical: 2),
                child: Text('• $skill'),
              ),
            ),
          );
        }

        if (children.isEmpty) {
          return _sectionCard(
            theme,
            'Learning Path',
            Icons.route,
            const Text('No recommendations yet'),
          );
        }

        return _sectionCard(
          theme,
          'Learning Path',
          Icons.route,
          Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: children,
          ),
        );
      },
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
          LayoutBuilder(
            builder: (context, constraints) {
              if (constraints.maxWidth >= 760) {
                return IntrinsicHeight(
                  child: Row(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      Expanded(child: _buildAdviceSection(theme)),
                      const SizedBox(width: 16),
                      Expanded(child: _buildLearningPathSection(theme)),
                    ],
                  ),
                );
              }
              return Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  _buildAdviceSection(theme),
                  const SizedBox(height: 16),
                  _buildLearningPathSection(theme),
                ],
              );
            },
          ),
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
