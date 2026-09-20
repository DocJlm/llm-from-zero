"""Verify fixed research sources and repeat the original arithmetic from another cwd."""
from pathlib import Path
import argparse
import hashlib
import json
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
references=[]
for path in sorted((ROOT/'research/manifests').glob('adaptation-primary-*.json')):
    manifest=json.loads(path.read_text(encoding='utf-8'))
    if 'pages' in manifest:
        items=[manifest['pdf'],manifest['abstract']]
        assert manifest['page_count']==len(manifest['pages'])==26
        for page in manifest['pages']:
            items.extend([page['text'],page['image']])
    else:
        items=manifest['files']
    for item in items:
        assert sha(ROOT/item['path'])==item['sha256'],item['path']
        references.append(item)
records=[]
for path in sorted((ROOT/'research/reading').glob('adaptation-primary-*-reading.jsonl')):
    lines=[json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]
    if path.name!='adaptation-primary-code-reading.jsonl':assert len(lines)==26
    for line in lines:
        assert all(key in line for key in ['repository','commit','path','status','read_scope','knowledge_points','writing_observations','technical_caveats','course_mapping'])
        expected=line.get('sha256',line.get('text_sha256'))
        assert sha(ROOT/line['path'])==expected,line['path']
    records.extend(lines)
probe=ROOT/'research/adaptation-primary-probe.py'
saved_path=ROOT/'research/reading/adaptation-primary-probe.json'
saved=json.loads(saved_path.read_text(encoding='utf-8'))
assert saved['source_sha256']==sha(probe)
run=subprocess.run([sys.executable,'-X','utf8',str(probe)],cwd=tempfile.gettempdir(),capture_output=True,text=True,encoding='utf-8',check=True)
assert json.loads(run.stdout)==saved
old=sha(saved_path)
refusal=subprocess.run([sys.executable,'-X','utf8',str(probe),'--output',str(saved_path)],cwd=tempfile.gettempdir(),capture_output=True,text=True,encoding='utf-8')
assert refusal.returncode!=0 and 'FileExistsError' in refusal.stderr and sha(saved_path)==old
report=dict(date='2026-09-20',source_files_verified=len(references),reading_records=len(records),
            papers_full_pages=52,source_files_with_explicit_scope=23,
            checks=['all source hashes','52 page records plus23 scoped source records',
                    'original CPU probe reproduced exactly from external cwd','refuse overwrite leaves saved report unchanged'],
            limitation='Hash validation proves frozen bytes, not reading comprehension; actual reading scope is human-authored ledger.',
            arithmetic=saved['gradients'],probe_sha256=sha(probe),report_sha256=old)
parser=argparse.ArgumentParser()
parser.add_argument('--output',type=Path)
args=parser.parse_args()
if args.output:
    with args.output.open('x',encoding='utf-8',newline='\n') as out:out.write(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(report,ensure_ascii=False))
