import 'package:flutter/material.dart';

class SkillSection extends StatelessWidget {
  final String title;
  final IconData icon;
  final Color color;
  final List<dynamic> skills;
  final String evidenceKey;
  final String scoreKey;

  const SkillSection({
    super.key,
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
