from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def row(p):
    b=p.read_bytes();return {'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
assert read(D/'final-evidence.json')['local_functional_acceptance']
files=[row(R/p) for p in read(D/'font-edits-v2.json')['changed_files']]
for p in ['research/reading/table-reader-font-v1.md','research/table-reader-font-acceptance-v1.json']:files.append(row(R/p))
screens=read(D/'matrix-final-summary.json')['screenshots']
for x in screens:assert row(R/x['path'])==x
excluded={'formal-lock.json','staging-check.json','seal-v1.log','seal-v1.status.json','stage-v1.log','stage-v1.status.json'}
evidence=[row(p) for p in sorted(D.rglob('*')) if p.is_file() and p.name not in excluded]
out={'baseline':read(D/'start.json')['parent_commit'],'files':files,'screenshots':screens,'evidence_files':evidence,'note':'Hash seal for local review evidence; mutable staging/commit observations are deliberately outside this seal. The 223 before snapshots and superseded patch artifacts remain evidence, not current product source.'}
with (D/'formal-lock.json').open('x',encoding='utf8') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'passed':True,'formal_files':len(files),'screenshots':len(screens),'evidence_files':len(evidence)}))
