"""Refresh only this research group's status; never marks unread files as read."""
import collections, hashlib, json
from pathlib import Path

base = Path(__file__).resolve().parents[2]
reading = base / 'research/reading'
names = 'unlock-deepseek hello-gpu self-llm handy-ollama llm-deploy zero-to-sglang llm-universe llm-cookbook all-in-rag hello-agents start-mllm'.split()
records = {}
read_rows = []
for path in sorted(reading.glob('systems-batch*.jsonl')):
    for line in path.read_text(encoding='utf-8').splitlines():
        row = json.loads(line)
        key = row['repository'], row['path']
        assert key not in records, key
        records[key] = row, path.relative_to(base).as_posix()
        read_rows.append(row)
triage = [json.loads(l) for l in (reading/'systems-triage.jsonl').read_text(encoding='utf-8').splitlines()]
for path in sorted(reading.glob('systems-partial*.jsonl')):
    for line in path.read_text(encoding='utf-8').splitlines():
        row = json.loads(line)
        records.setdefault((row['repository'], row['path']), (row, path.relative_to(base).as_posix()))
for row in triage:
    records.setdefault((row['repository'], row['path']), (row, 'research/reading/systems-triage.jsonl'))
manifest_entries = {}
downloaded, failures = 0, []
for name in names:
    path = base / f'research/manifests/datawhalechina--{name}.json'
    manifest = json.loads(path.read_text(encoding='utf-8'))
    for entry in manifest['files']:
        key = manifest['repository'], entry['path']
        if key in records:
            row, ledger = records[key]
            assert row['commit'] == manifest['commit']
            entry['reading_state'] = row['status']
            entry['reading_record'] = ledger
        if entry.get('download_state') == 'downloaded':
            downloaded += 1
            source = base / '.references' / manifest['repository'] / entry['path']
            if hashlib.sha256(source.read_bytes()).hexdigest() != entry['sha256']:
                failures.append(key)
        manifest_entries[key] = entry
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
inventory_path = reading/'systems-inventory.json'
inventory = json.loads(inventory_path.read_text(encoding='utf-8'))
for repo in inventory['repositories']:
    for entry in repo['inventory']:
        fresh = manifest_entries[(repo['repository'], entry['path'])]
        for field in ('reading_state', 'reading_record', 'download_state', 'sha256'):
            if field in fresh:
                entry[field] = fresh[field]
inventory_path.write_text(json.dumps(inventory, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
queue_path = reading/'systems-queue.jsonl'
queue = [json.loads(l) for l in queue_path.read_text(encoding='utf-8').splitlines()]
queue = [r for r in queue if (r['repository'], r['path']) not in records or records[(r['repository'], r['path'])][0]['status'] == 'partial']
queue_path.write_text(''.join(json.dumps(r, ensure_ascii=False)+'\n' for r in queue), encoding='utf-8')
validation_path = reading/'systems-validation.json'
validation = json.loads(validation_path.read_text(encoding='utf-8'))
validation.update(source_files_downloaded=downloaded, hash_verification_failed=failures,
    incomplete_upstream_drafts_read=sum('incomplete_upstream' in r.get('record_kind','') for r in read_rows),
    reading_records=len(read_rows), independent_complete_articles=sum(r.get('record_kind')=='independent_article' and r.get('status')=='full_text_read' for r in read_rows),
    queue_records=len(queue), priority_counts=dict(collections.Counter(str(r['priority']) for r in queue)))
validation_path.write_text(json.dumps(validation, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
print(json.dumps(validation, ensure_ascii=False, indent=2))
