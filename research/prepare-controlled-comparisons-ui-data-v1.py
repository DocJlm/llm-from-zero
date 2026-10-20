from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/controlled-comparisons-ui-data-v1';OUT.mkdir(exist_ok=False)
paths=[
    'labs/118-controlled-comparisons/author-table-v1.json',
    'labs/118-controlled-comparisons/compare_v1.py',
    'labs/118-controlled-comparisons/study-design-v1.json',
    'labs/118-controlled-comparisons/results/reference-v1/execution/report.json'
]
sources=[{'path':p,'bytes':len((ROOT/p).read_bytes()),'sha256':hashlib.sha256((ROOT/p).read_bytes()).hexdigest()} for p in paths]
report=json.loads((ROOT/paths[-1]).read_bytes())
data={
    'scope':'View retained author-table arithmetic and real standard-library RNG draws; no model measurements or new execution',
    'fixture':json.loads((ROOT/paths[0]).read_bytes()),
    'question':report['question'],'parent':report['parent'],'rng':report['rng'],
    'runtime':{key:report['runtime'][key] for key in ['python','implementation']},
    'sources':sources
}
target=ROOT/'docs/.vitepress/theme/data/controlled-comparisons-examples.json'
assert not target.exists();target.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
record={'passed':True,'scope':'copy retained records; no arithmetic or random-generation rerun',
    'source_report':sources[-1],'data':{'path':target.relative_to(ROOT).as_posix(),'bytes':target.stat().st_size,'sha256':hashlib.sha256(target.read_bytes()).hexdigest()},
    'author_scores':32,'weightings':2,'rng_paths':4}
(OUT/'record.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(record,ensure_ascii=False))
