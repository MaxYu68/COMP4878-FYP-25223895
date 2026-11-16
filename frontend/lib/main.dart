import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;

const apiBase = 'http://127.0.0.1:5000';

void main() {
  runApp(const MyApp());
}

class MyApp extends StatelessWidget {
  const MyApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(title: 'Career Platform', home: const JobsPage());
  }
}

class JobsPage extends StatefulWidget {
  const JobsPage({super.key});

  @override
  State<JobsPage> createState() => _JobsPageState();
}

class _JobsPageState extends State<JobsPage> {
  final _resumeController = TextEditingController();
  List<dynamic> _jobs = [];
  int? _selectedJobId;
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
    super.dispose();
  }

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
      appBar: AppBar(title: const Text('Jobs')),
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
          : Column(
              children: [
                Expanded(
                  child: ListView.builder(
                    itemCount: _jobs.length,
                    itemBuilder: (context, index) {
                      final job = _jobs[index] as Map<String, dynamic>;
                      final jobId = job['job_id'] as int;
                      final selected = jobId == _selectedJobId;
                      return ListTile(
                        selected: selected,
                        leading: Icon(
                          selected
                              ? Icons.radio_button_checked
                              : Icons.radio_button_unchecked,
                        ),
                        title: Text(job['job_title'] ?? ''),
                        subtitle: Text(job['company'] ?? ''),
                        onTap: () {
                          setState(() => _selectedJobId = jobId);
                        },
                      );
                    },
                  ),
                ),
                Padding(
                  padding: const EdgeInsets.all(16),
                  child: Column(
                    children: [
                      TextField(
                        controller: _resumeController,
                        maxLines: 5,
                        decoration: const InputDecoration(
                          border: OutlineInputBorder(),
                          labelText: 'Resume text',
                        ),
                      ),
                      const SizedBox(height: 12),
                      SizedBox(
                        width: double.infinity,
                        child: ElevatedButton(
                          onPressed: _submitting ? null : _submit,
                          child: _submitting
                              ? const SizedBox(
                                  height: 16,
                                  width: 16,
                                  child: CircularProgressIndicator(
                                    strokeWidth: 2,
                                  ),
                                )
                              : const Text('Match'),
                        ),
                      ),
                    ],
                  ),
                ),
              ],
            ),
    );
  }
}

class ResultPage extends StatelessWidget {
  final Map<String, dynamic> result;

  const ResultPage({super.key, required this.result});

  @override
  Widget build(BuildContext context) {
    final job = result['job'] as Map<String, dynamic>? ?? {};
    final matched = result['matched_skills'] as List<dynamic>? ?? const [];
    final missing = result['missing_skills'] as List<dynamic>? ?? const [];
    final rate = result['match_rate'] as num?;
    final rateText = rate == null
        ? 'N/A'
        : '${(rate * 100).toStringAsFixed(1)}%';

    return Scaffold(
      appBar: AppBar(title: const Text('Match Result')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Text(
            job['job_title'] ?? '',
            style: Theme.of(context).textTheme.titleLarge,
          ),
          Text(job['company'] ?? ''),
          const SizedBox(height: 16),
          Text(
            'Match rate: $rateText',
            style: Theme.of(context).textTheme.titleMedium,
          ),
          const SizedBox(height: 16),
          const Text(
            'Matched skills',
            style: TextStyle(fontWeight: FontWeight.bold),
          ),
          if (matched.isEmpty)
            const ListTile(title: Text('None'))
          else
            ...matched.map(
              (skill) => ListTile(
                dense: true,
                title: Text(skill['jd_requirement'] ?? ''),
                subtitle: Text(
                  '${skill['matched_by_resume'] ?? ''} '
                  '(${(skill['similarity'] * 100).toStringAsFixed(1) ?? ''}%)',
                ),
              ),
            ),
          const SizedBox(height: 16),
          const Text(
            'Missing skills',
            style: TextStyle(fontWeight: FontWeight.bold),
          ),
          if (missing.isEmpty)
            const ListTile(title: Text('None'))
          else
            ...missing.map(
              (skill) => ListTile(
                dense: true,
                title: Text(skill['jd_requirement'] ?? ''),
                subtitle: Text(
                  '${skill['closest_match_attempt'] ?? ''} '
                  '(${(skill['best_score'] * 100).toStringAsFixed(1) ?? ''}%)',
                ),
              ),
            ),
        ],
      ),
    );
  }
}
