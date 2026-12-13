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
seen = set()
for line in (base / 'systems-corpus-media-audit.jsonl').read_text(encoding='utf-8').splitlines():
    media = json.loads(line)
    key = media['repository'], media['path']
    if key in seen:
        raise ValueError(f'Duplicate media record: {key}')
    seen.add(key)
    context = contexts.get(key)
    if context and (context['commit'] != media['commit'] or
                    context.get('sha256', media.get('sha256')) != media.get('sha256') or
                    not context['classification_evidence']):
        raise ValueError(f'Wrong revision, digest or missing context evidence: {key}')
    rows.append({
        'repository': media['repository'], 'commit': media['commit'],
        'path': media['path'], 'sha256': media.get('sha256'),
        'reading_status': media['reading_status'], 'reading_scope': media.get('read_scope'),
        'category': context['category'] if context else 'context_classification_pending',
        'context_evidence': context, 'classification_complete': context is not None,
        'note': 'No uninspected media is excluded by extension or missing lexical reference.',
    })

audit = json.loads((base / 'systems-corpus-audit-summary.json').read_text(encoding='utf-8'))
if contexts.keys() - seen:
    raise ValueError('Some context records have no matching media path')
pending = sum(row['reading_status']=='unrecorded' for row in rows)
if (len(rows), pending) != (audit['media_files'], audit['media_no_individual_record']):
    raise ValueError('Media records and source audit counts differ')
summary = {
    'checkpoint': max(checkpoints), 'total_media': len(rows),
    'context_classified': len(contexts),
    'category_counts': dict(Counter(row['category'] for row in rows)),
    'media_without_individual_record': audit['media_no_individual_record'],
    'review_complete': False,
    'caveat': 'Earlier records retain their original scope. Context classification does not establish full reading, playback or execution.',
}
(base / 'systems-media-context-coverage.jsonl').write_text(
    ''.join(json.dumps(row, ensure_ascii=False) + '\n' for row in rows), encoding='utf-8', newline='\r\n')
(base / 'systems-media-context-summary.json').write_text(
    json.dumps(summary, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\r\n')
print(json.dumps(summary, ensure_ascii=False, indent=2))
