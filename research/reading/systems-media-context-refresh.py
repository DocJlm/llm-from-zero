"""Merge explicit, per-image context review; never infer reviewed status."""
from collections import Counter
import json
from pathlib import Path

base = Path(__file__).resolve().parent
contexts = {}
checkpoints = []
for file in sorted(base.glob('systems-media-context-batch*.jsonl')):
    checkpoints.append(int(file.stem.split('batch')[-1]))
    for line in file.read_text(encoding='utf-8').splitlines():
        row = json.loads(line)
        key = row['repository'], row['path']
        if key in contexts:
            raise ValueError(f'Duplicate explicit context record: {key}')
        row['classification_ledger'] = file.name
        contexts[key] = row

rows = []
for line in (base / 'systems-corpus-media-audit.jsonl').read_text(encoding='utf-8').splitlines():
    media = json.loads(line)
    context = contexts.get((media['repository'], media['path']))
    rows.append({
        'repository': media['repository'], 'commit': media['commit'],
        'path': media['path'], 'sha256': media.get('sha256'),
        'reading_status': media['reading_status'], 'reading_scope': media.get('read_scope'),
        'category': context['category'] if context else 'context_classification_pending',
        'context_evidence': context, 'classification_complete': context is not None,
        'note': 'No uninspected media is excluded by extension or missing lexical reference.',
    })

(base / 'systems-media-context-coverage.jsonl').write_text(
    ''.join(json.dumps(row, ensure_ascii=False) + '\n' for row in rows), encoding='utf-8')
audit = json.loads((base / 'systems-corpus-audit-summary.json').read_text(encoding='utf-8'))
summary = {
    'checkpoint': max(checkpoints), 'total_media': len(rows),
    'context_classified': len(contexts),
    'category_counts': dict(Counter(row['category'] for row in rows)),
    'media_without_individual_record': audit['media_no_individual_record'],
    'review_complete': False,
    'caveat': 'Previous media records retain their own actual read_scope. Context classification remains pending for earlier records until individually reconciled. Download/filename/reference extraction never marks viewing complete.',
}
(base / 'systems-media-context-summary.json').write_text(
    json.dumps(summary, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(json.dumps(summary, ensure_ascii=False, indent=2))
