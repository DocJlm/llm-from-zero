"""Find Markdown paths in the fixed manifests which still need a reading disposition."""
from collections import Counter, defaultdict
from pathlib import Path
from datetime import date
import json

HERE = Path(__file__).resolve().parent
RESEARCH = HERE.parent
paths = {}
for p in sorted((RESEARCH / 'manifests').glob('datawhalechina--*.json')):
    manifest = json.loads(p.read_bytes())
    for entry in manifest['files']:
        if entry['path'].lower().endswith(('.md','.mdx','.rst')):
            paths[manifest['repository'], manifest['commit'], entry['path']] = entry

evidence = defaultdict(list)
for p in sorted((RESEARCH / 'reading').glob('*.jsonl')):
    with p.open(encoding='utf-8-sig') as stream:
        for i,line in enumerate(stream,1):
            if 'datawhalechina/' not in line:
                continue
            r = json.loads(line)
            if not isinstance(r,dict):
                continue
            key = (r.get('repository'),r.get('commit'),r.get('path'))
            if not all(isinstance(x,str) for x in key) or key not in paths:
                continue
            scope = r.get('read_scope') or r.get('scope')
            notes = any(r.get(k) for k in ['knowledge_points','technical_caveats','writing_observations','observation','teaching_observation'])
            evidence[key].append((r.get('status'),bool(scope and notes),p.name,i))

counts = Counter()
per_repo = defaultdict(Counter)
pending = []
for key,entry in sorted(paths.items()):
    refs = evidence[key]
    statuses = {r[0] for r in refs}
    if any(status == 'full_text_read' and notes for status,notes,_,_ in refs):
        label = 'scoped_full_read_record_with_notes'
    elif 'duplicate' in statuses:
        label = 'duplicate_record'
    elif 'non_tutorial' in statuses:
        label = 'non_tutorial_record'
    else:
        label = 'other_record' if refs else 'no_exact_key'
        pending.append({'repo':key[0],'commit':key[1],'path':key[2],'blob':entry['blob_sha'],'bytes':entry['bytes'],'records':refs})
    counts[label] += 1
    per_repo[key[0]][label] += 1

report = {'date':date.today().isoformat(),'scope':'Fixed manifest Markdown, MDX and reStructuredText paths. Missing exact keys still need relevance, alternate schemas and duplicate mappings checked.',
          'paths':len(paths),'classes':dict(counts),'by_repository':dict(per_repo),'pending':pending,'new_reading_credit':0}
(HERE/'text-queue.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({'total':len(paths),'classes':dict(counts),'pending':len(pending),'sample':[(r['repo'],r['path']) for r in pending[:12]]},ensure_ascii=False))
