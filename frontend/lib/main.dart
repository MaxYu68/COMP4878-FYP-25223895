import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'package:url_launcher/url_launcher.dart';

const apiBase = 'http://127.0.0.1:5000';

const _sampleResume =
    'Python, Java, SQL\n'
    'Built REST APIs with Flask and MySQL\n'
    'Used Git and Docker in group projects';

void main() {
  runApp(const MyApp());
}

class MyApp extends StatelessWidget {
  const MyApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Career Platform',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(colorSchemeSeed: Colors.indigo, useMaterial3: true),
      home: const JobsPage(),
    );
  }
}

/// Opens a job posting in the browser / external app.
Future<void> openJobUrl(BuildContext context, String? url) async {
  final uri = Uri.tryParse(url ?? '');
  if (uri == null || !uri.hasScheme) {
    ScaffoldMessenger.of(context).showSnackBar(
      const SnackBar(content: Text('No source link for this job')),
    );
    return;
  }
  final ok = await launchUrl(uri, mode: LaunchMode.externalApplication);
  if (!ok && context.mounted) {
    ScaffoldMessenger.of(
      context,
    ).showSnackBar(const SnackBar(content: Text('Could not open link')));
  }
}

class JobsPage extends StatefulWidget {
  const JobsPage({super.key});

  @override
  State<JobsPage> createState() => _JobsPageState();
}

class _JobsPageState extends State<JobsPage> {
  final _resumeController = TextEditingController();
  final _searchController = TextEditingController();
  List<dynamic> _jobs = [];
  int? _selectedJobId;
  String _query = '';
  bool _loading = true;
  bool _submitting = false;
  String? _error;

  @override
  void initState() {
    super.initState();
    _loadJobs();
  }

  @override
  void dispose() {
    _resumeController.dispose();
    _searchController.dispose();
    super.dispose();
  }

  List<Map<String, dynamic>> get _filteredJobs {
    final q = _query.toLowerCase();
    return _jobs.cast<Map<String, dynamic>>().where((j) {
      if (q.isEmpty) return true;
      final title = (j['job_title'] ?? '').toString().toLowerCase();
      final company = (j['company'] ?? '').toString().toLowerCase();
      return title.contains(q) || company.contains(q);
    }).toList();
  }

  Map<String, dynamic>? get _selectedJob => _jobs
      .cast<Map<String, dynamic>>()
      .where((j) => j['job_id'] == _selectedJobId)
      .firstOrNull;

  bool get _canSubmit =>
      !_submitting &&
      _selectedJobId != null &&
      _resumeController.text.trim().isNotEmpty;

  Future<void> _loadJobs() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final res = await http.get(Uri.parse('$apiBase/jobs'));
      if (res.statusCode != 200) {
        throw Exception('HTTP ${res.statusCode}');
      }
      setState(() {
        _jobs = jsonDecode(res.body) as List<dynamic>;
        _loading = false;
      });
    } catch (e) {
      setState(() {
        _error = e.toString();
        _loading = false;
      });
    }
  }

  Future<void> _submit() async {
    final resumeText = _resumeController.text.trim();
    if (_selectedJobId == null || resumeText.isEmpty) return;

    setState(() => _submitting = true);
    try {
      final res = await http.post(
        Uri.parse('$apiBase/match'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({'job_id': _selectedJobId, 'resume_text': resumeText}),
      );
      final data = jsonDecode(res.body) as Map<String, dynamic>;
      if (res.statusCode != 200) {
        throw Exception(data['error'] ?? 'HTTP ${res.statusCode}');
      }
      if (!mounted) return;
      setState(() => _submitting = false);
      Navigator.push(
        context,
        MaterialPageRoute(builder: (_) => ResultPage(result: data)),
      );
    } catch (e) {
      if (!mounted) return;
      setState(() => _submitting = false);
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(SnackBar(content: Text(e.toString())));
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Skill Gap Analyzer'),
        actions: [
          IconButton(
            tooltip: 'Reload jobs',
            icon: const Icon(Icons.refresh),
            onPressed: _loadJobs,
          ),
        ],
      ),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : _error != null
          ? Center(
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Text(_error!),
                  const SizedBox(height: 8),
                  ElevatedButton(
                    onPressed: _loadJobs,
                    child: const Text('Retry'),
                  ),
                ],
              ),
            )
          : Center(
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 1200),
                child: LayoutBuilder(
                  builder: (context, constraints) {
                    final wide = constraints.maxWidth >= 900;
                    if (wide) {
                      return Row(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Expanded(flex: 3, child: _buildJobList()),
                          const VerticalDivider(width: 1),
                          Expanded(flex: 2, child: _buildResumePanel()),
                        ],
                      );
                    }
                    return Column(
                      children: [
                        Expanded(flex: 3, child: _buildJobList()),
                        const Divider(height: 1),
                        Flexible(flex: 2, child: _buildResumePanel()),
                      ],
                    );
                  },
                ),
              ),
            ),
    );
  }

  Widget _buildJobList() {
    final jobs = _filteredJobs;
    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(16, 16, 16, 8),
          child: TextField(
            controller: _searchController,
            decoration: const InputDecoration(
              prefixIcon: Icon(Icons.search),
              hintText: 'Search job title or company',
              border: OutlineInputBorder(),
              isDense: true,
            ),
            onChanged: (v) => setState(() => _query = v.trim()),
          ),
        ),
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: 16),
          child: Align(
            alignment: Alignment.centerLeft,
            child: Text(
              '${jobs.length} jobs',
              style: Theme.of(context).textTheme.labelMedium,
            ),
          ),
        ),
        Expanded(
          child: ListView.builder(
            padding: const EdgeInsets.fromLTRB(16, 8, 16, 16),
            itemCount: jobs.length,
            itemBuilder: (context, index) {
              final job = jobs[index];
              final jobId = job['job_id'] as int;
              return _JobCard(
                job: job,
                selected: jobId == _selectedJobId,
                onTap: () => setState(() => _selectedJobId = jobId),
                onOpenLink: () =>
                    openJobUrl(context, job['source_url'] as String?),
              );
            },
          ),
        ),
      ],
    );
  }

  Widget _buildResumePanel() {
    final theme = Theme.of(context);
    final job = _selectedJob;
    return SingleChildScrollView(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text('Your skills', style: theme.textTheme.titleMedium),
          const SizedBox(height: 4),
          Text(
            job == null
                ? 'Select a job on the left first'
                : 'Matching against: ${job['job_title'] ?? ''}',
            style: theme.textTheme.bodySmall,
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
          ),
          const SizedBox(height: 12),
          TextField(
            controller: _resumeController,
            minLines: 5,
            maxLines: 10,
            onChanged: (_) => setState(() {}),
            decoration: const InputDecoration(
              border: OutlineInputBorder(),
              labelText: 'Resume text or skills',
              hintText: 'e.g. Python, Docker, SQL\nor paste resume lines',
              helperText: 'Separate skills with commas or new lines',
              alignLabelWithHint: true,
            ),
          ),
          const SizedBox(height: 8),
          Align(
            alignment: Alignment.centerLeft,
            child: TextButton.icon(
              onPressed: () {
                _resumeController.text = _sampleResume;
                setState(() {});
              },
              icon: const Icon(Icons.description_outlined),
              label: const Text('Load sample resume'),
            ),
          ),
          const SizedBox(height: 8),
          FilledButton.icon(
            onPressed: _canSubmit ? _submit : null,
            icon: _submitting
                ? const SizedBox(
                    height: 16,
                    width: 16,
                    child: CircularProgressIndicator(strokeWidth: 2),
                  )
                : const Icon(Icons.analytics_outlined),
            label: Text(_submitting ? 'Analysing skills...' : 'Match'),
          ),
        ],
      ),
    );
  }
}

class _JobCard extends StatelessWidget {
  final Map<String, dynamic> job;
  final bool selected;
  final VoidCallback onTap;
  final VoidCallback onOpenLink;

  const _JobCard({
    required this.job,
    required this.selected,
    required this.onTap,
    required this.onOpenLink,
  });

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    final hasUrl = (job['source_url'] ?? '').toString().isNotEmpty;
    return Card(
      elevation: selected ? 2 : 0,
      color: selected ? cs.primaryContainer : cs.surfaceContainerLow,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(12),
        side: BorderSide(color: selected ? cs.primary : cs.outlineVariant),
      ),
      child: ListTile(
        onTap: onTap,
        leading: CircleAvatar(
          backgroundColor: selected ? cs.primary : cs.secondaryContainer,
          foregroundColor: selected ? cs.onPrimary : cs.onSecondaryContainer,
          child: Icon(selected ? Icons.check : Icons.work_outline),
        ),
        title: Text(
          job['job_title'] ?? '',
          maxLines: 2,
          overflow: TextOverflow.ellipsis,
          style: const TextStyle(fontWeight: FontWeight.w600),
        ),
        subtitle: Text(job['company'] ?? ''),
        trailing: hasUrl
            ? IconButton(
                tooltip: 'Open job posting',
                icon: const Icon(Icons.open_in_new),
                onPressed: onOpenLink,
              )
            : null,
      ),
    );
  }
}

class ResultPage extends StatelessWidget {
  final Map<String, dynamic> result;

  const ResultPage({super.key, required this.result});

  Color _rateColor(double rate, ColorScheme cs) {
    if (rate >= 0.7) return Colors.green;
    if (rate >= 0.4) return Colors.orange;
    return cs.error;
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final job = result['job'] as Map<String, dynamic>? ?? {};
    final matched = result['matched_skills'] as List<dynamic>? ?? const [];
    final missing = result['missing_skills'] as List<dynamic>? ?? const [];
    final rate = (result['match_rate'] as num?)?.toDouble();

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
          _SkillSection(
            title: 'Matched skills',
            icon: Icons.check_circle,
            color: Colors.green,
            skills: matched,
            evidenceKey: 'matched_by_resume',
            scoreKey: 'similarity',
          ),
          const SizedBox(height: 8),
          _SkillSection(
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

class _SkillSection extends StatelessWidget {
  final String title;
  final IconData icon;
  final Color color;
  final List<dynamic> skills;
  final String evidenceKey;
  final String scoreKey;

  const _SkillSection({
    required this.title,
    required this.icon,
    required this.color,
    required this.skills,
    required this.evidenceKey,
    required this.scoreKey,
  });

  @override
  Widget build(BuildContext context) {
    return Card(
      child: ExpansionTile(
        initiallyExpanded: true,
        leading: Icon(icon, color: color),
        title: Text('$title (${skills.length})'),
        children: skills.isEmpty
            ? [const ListTile(title: Text('None'))]
            : skills.map((s) {
                final score = (s[scoreKey] as num?)?.toDouble();
                final label = score == null
                    ? ''
                    : score == 1.0
                    ? 'Exact'
                    : '${(score * 100).toStringAsFixed(0)}%';
                return ListTile(
                  dense: true,
                  leading: Icon(icon, color: color, size: 20),
                  title: Text(s['jd_requirement'] ?? ''),
                  subtitle: Text(
                    s[evidenceKey] ?? '',
                    maxLines: 2,
                    overflow: TextOverflow.ellipsis,
                  ),
                  trailing: Text(label),
                );
              }).toList(),
      ),
    );
  }
}
