import 'package:flutter/material.dart';

import '../config.dart';
import '../services/api_service.dart';
import '../utils/url_utils.dart';
import '../widgets/job_card.dart';
import 'result_page.dart';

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
      final jobs = await fetchJobs();
      setState(() {
        _jobs = jobs;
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
      final data = await matchJob(
        jobId: _selectedJobId!,
        resumeText: resumeText,
      );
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
              return JobCard(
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
                _resumeController.text = sampleResume;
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
