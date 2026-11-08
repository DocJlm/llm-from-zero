"""Connect fixed upstream PDF paths to their original, bounded reading records."""
from collections import Counter, defaultdict
from hashlib import sha1
import json
from pathlib import Path

import fitz

HERE = Path(__file__).resolve().parent
RESEARCH = HERE.parent
ROOT = RESEARCH.parent
sources = {}
for manifest_path in sorted((RESEARCH/'manifests').glob('datawhalechina--*.json')):
    manifest = json.loads(manifest_path.read_bytes())
    for item in manifest['files']:
        if item['path'].lower().endswith('.pdf'):
            key = (manifest['repository'],manifest['commit'],item['path'])
            sources[key] = item

notes = defaultdict(list)
for ledger in sorted((RESEARCH/'reading').glob('*.jsonl')):
    with ledger.open(encoding='utf-8-sig') as stream:
        for line_number, line in enumerate(stream,1):
            if '.pdf' not in line.lower() or 'datawhalechina/' not in line:
                continue
            entry = json.loads(line)
            if not isinstance(entry,dict):
                continue
            key = tuple(entry.get(k) for k in ('repository','commit','path'))
            if not all(isinstance(x,str) for x in key) or key not in sources:
                continue
            scope = entry.get('read_scope') or entry.get('scope')
            note_fields = [k for k in ('knowledge_points','teaching_observation','observation',
                                       'writing_observations','technical_caveats') if entry.get(k)]
            notes[key].append({'file':ledger.relative_to(RESEARCH).as_posix(),'line':line_number,
                               'status':entry.get('status'),'scope':scope,'note_fields':note_fields})

rows = []
for key, item in sorted(sources.items()):
    repo,rev,name = key
    path = ROOT/'.references'/repo/name
    rows.append({'repository':repo,'commit':rev,'path':name,'git_blob':item['blob_sha'],
                 'bytes':item['bytes'],'records':notes[key]})
    row = rows[-1]
    if not path.is_file():
        row['local']='missing'
        continue
    raw = path.read_bytes()
    actual = sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
    assert actual==item['blob_sha'] and len(raw)==item['bytes'],name
    row['local']='verified_git_blob'
    if not raw.startswith(b'%PDF-'):
        row['container']='non_pdf_or_pointer'
        continue
    with fitz.open(stream=raw,filetype='pdf') as pdf:
        row['pdf_pages']=pdf.page_count
        row['needs_password']=bool(pdf.needs_pass)

report={'scope':'Fixed Git manifests and exact repository/commit/path joins. Page counts come from the verified local containers. Original reading scopes remain attached; metadata inspection confers no full-reading credit.',
        'paths':len(rows),'distinct_blobs':len({r['git_blob'] for r in rows}),
        'local_states':dict(Counter(r['local'] for r in rows)),
        'paths_with_exact_record':sum(bool(r['records']) for r in rows),
        'new_reading_credit':0,'rows':rows}
(HERE/'pdfs.json').write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode())
print({k:v for k,v in report.items() if k!='rows'})
for row in rows:
    print(row['repository'].split('/')[-1], row['path'], row.get('pdf_pages'), sorted({str(r['status']) for r in row['records']}))
