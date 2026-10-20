from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/'labs/117-replication-target'
OUT=ROOT/'research/replication-target-ui-data-v1';OUT.mkdir(exist_ok=False)
def identity(path):
    raw=path.read_bytes()
    return {'path':path.relative_to(ROOT).as_posix(),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
report_path=LAB/'results/reference-v1/execution/report.json'
report=json.loads(report_path.read_text(encoding='utf-8'))
assert report['passed'] and len(report['cases'])==9 and not report['paper_training_reproduced']
for name in ['fixture','protocol','harness','oracle']:
    entry=report['sources'][name]
    assert hashlib.sha256(Path(entry['path']).read_bytes()).hexdigest()==entry['sha256']
sources=[identity(LAB/name) for name in ['fixture-v1.json','protocol-v1.json','replicate_v1.py','oracle_v1.py']]+[identity(report_path)]
data={'scope':'retained finite CPU observations; UI does not execute upstream code or train a model',
      'fixture':json.loads((LAB/'fixture-v1.json').read_text(encoding='utf-8')),
      'protocol':json.loads((LAB/'protocol-v1.json').read_text(encoding='utf-8')),
      'runtime':{name:report['runtime'][name] for name in ['torch','device','threads','deterministic_algorithms']},
      'cases':report['cases'],'sources':sources}
target=ROOT/'docs/.vitepress/theme/data/replication-target-examples.json'
assert not target.exists()
target.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
record={'passed':True,'scope':'copy retained observations with identities; no Python numerical rerun',
        'source_report':identity(report_path),'data':identity(target),'cases':9,'states':45}
(OUT/'record.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'cases':9,'states':45,'new_upstream_execution':False,'data_bytes':target.stat().st_size}))
