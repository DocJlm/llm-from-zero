from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
assert json.loads((D/'portable-data-build-v1.status.json').read_bytes())['exit_code']==0
original=R/'labs/152-turning-boat/data-v1';rebuilt=R/'tmp/turning-boat-core-v1/bootstrap-extracted/152-turning-boat/data-v1'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
manifest=json.loads((original/'manifest.json').read_bytes());assert (original/'manifest.json').read_bytes()==(rebuilt/'manifest.json').read_bytes()
rows=manifest['files']+[{'path':'manifest.json','sha256':sha(original/'manifest.json'),'bytes':(original/'manifest.json').stat().st_size}]
assert {p.relative_to(rebuilt).as_posix() for p in rebuilt.rglob('*') if p.is_file()}=={r['path'] for r in rows}
for row in rows:
    p=rebuilt/row['path'];assert p.stat().st_size==row['bytes'] and sha(p)==row['sha256'],row['path']
report={'passed':True,'files_identical':len(rows),'payload_bytes':sum(r['bytes'] for r in rows),'manifest_sha256':sha(rebuilt/'manifest.json'),'method':'Original manifest bytes equal, complete path set equal, every rebuilt file rehashed against the accepted original manifest','neural_calls':0}
with (D/'rebuilt-comparison.json').open('x',encoding='utf8') as f:json.dump(report,f,ensure_ascii=False,indent=2);f.write('\n')
print(report)
