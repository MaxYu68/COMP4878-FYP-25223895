import 'package:flutter/material.dart';

class JobCard extends StatelessWidget {
  final Map<String, dynamic> job;
  final bool selected;
  final VoidCallback onTap;
  final VoidCallback onOpenLink;

  const JobCard({
    super.key,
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
