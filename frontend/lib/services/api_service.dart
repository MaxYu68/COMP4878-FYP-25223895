import 'dart:convert';

import 'package:http/http.dart' as http;

import '../config.dart';

Future<List<dynamic>> fetchJobs() async {
  final res = await http.get(Uri.parse('$apiBase/jobs'));
  if (res.statusCode != 200) {
    throw Exception('HTTP ${res.statusCode}');
  }
  return jsonDecode(res.body) as List<dynamic>;
}

Future<Map<String, dynamic>> matchJob({
  required int jobId,
  required String resumeText,
}) async {
  final res = await http.post(
    Uri.parse('$apiBase/match'),
    headers: {'Content-Type': 'application/json'},
    body: jsonEncode({'job_id': jobId, 'resume_text': resumeText}),
  );
  final data = jsonDecode(res.body) as Map<String, dynamic>;
  if (res.statusCode != 200) {
    throw Exception(data['error'] ?? 'HTTP ${res.statusCode}');
  }
  return data;
}

Future<String?> getAdvice({
  required String jobTitle,
  required List<String> matchedSkills,
  required List<String> missingSkills,
}) async {
  final res = await http
      .post(
        Uri.parse('$apiBase/advice'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({
          'job_title': jobTitle,
          'matched_skills': matchedSkills,
          'missing_skills': missingSkills,
        }),
      )
      .timeout(apiTimeout);
  final data = jsonDecode(res.body) as Map<String, dynamic>;
  if (res.statusCode != 200) {
    throw Exception(data['error'] ?? 'HTTP ${res.statusCode}');
  }
  return (data['advice'] as String?)?.trim();
}

Future<Map<String, dynamic>> getLearningPath({
  required int jobId,
  required List<String> missingSkills,
}) async {
  final res = await http
      .post(
        Uri.parse('$apiBase/learning-path'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({
          'job_id': jobId,
          'missing_skills': missingSkills,
        }),
      )
      .timeout(apiTimeout);
  final data = jsonDecode(res.body) as Map<String, dynamic>;
  if (res.statusCode != 200) {
    throw Exception(data['error'] ?? 'HTTP ${res.statusCode}');
  }
  return data;
}
