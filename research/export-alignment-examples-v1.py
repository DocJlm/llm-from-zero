"""Export verified saved Lab99 traces for UI; no new arithmetic/model predictions."""
from pathlib import Path
import hashlib
import json

ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/'labs/99-image-text-alignment'
RUN=LAB/'results/development-v1'
OUT=ROOT/'docs/.vitepress/theme/data/alignment-examples.json'
REPORT=ROOT/'research/alignment-example-export-v1.json'


def read(p):return json.loads(p.read_text(encoding='utf-8'))
def identity(p):
    b=p.read_bytes()
    return dict(path=p.relative_to(ROOT).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def verify(r,base):
    a=identity(base/r['path'])
    assert (a['bytes'],a['sha256'])==(r['bytes'],r['sha256']),r['path']
def save(p,obj):
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('x',encoding='utf-8',newline='\n') as s:
        json.dump(obj,s,ensure_ascii=False,allow_nan=False,indent=2);s.write('\n')


def main():
    if OUT.exists() or REPORT.exists():raise RuntimeError('preserve existing export')
    acceptance=read(ROOT/'research/alignment-lab-acceptance-v1.json')
    run_identity=next(r for r in acceptance['runs'] if r['run']=='development-v1')
    verify(run_identity['report'],ROOT);verify(run_identity['manifest'],ROOT)
    manifest={r['path']:r for r in read(RUN/'manifest.json')['files']}
    report=read(RUN/'report.json')
    assert report['passed']==65 and report['failed']==0
    modes=dict(scores=['C01','C02','S01'],relations=['R01','R02','C07','M01','M02','M07'],blocks=['C02','C03','S02','S05'])
    labels=dict(C01='两对正交向量 · CLIP',C02='三个配对 · 行列竞争不同',S01='同样正交向量 · Sigmoid',
                R01='原来只有两个候选',R02='增加一个相同候选',C07='两个文字向量相同，ID仍不同',
                M01='多个正对 · 总概率目标',M02='同一关系 · 每正对CE平均',M07='不确定的配对从候选排除',
                C03='文本ID重排 · 2×1分块',S02='逐对Sigmoid · 2×2分块',S05='两图三文 · 矩形与尾块')
    cases={}
    for cid in dict.fromkeys(c for entries in modes.values() for c in entries):
        name=f'cases/{cid}/trace.json'
        verify(manifest[name],RUN)
        trace=read(RUN/name)
        assert trace['status']=='complete' and trace['stage']=='complete'
        verify(trace['input_identity'],ROOT)
        fixture=read(ROOT/trace['input_identity']['path'])
        assert [v['id'] for v in fixture['images']]==trace['full']['image_ids']
        assert [v['id'] for v in fixture['texts']]==trace['full']['text_ids']
        cases[cid]=dict(id=cid,label=labels[cid],parameters=trace['parameters'],full=trace['full'],
                        blocks=trace['blocked']['blocks'],coverage=trace['blocked']['coverage'],
                        source=identity(RUN/name),input=trace['input_identity'])
    inputs=LAB/'real-model-inputs'
    input_manifest={r['path']:r for r in read(inputs/'manifest.json')['files']}
    dataset=read(inputs/'dataset.json')
    materials=[]
    public=ROOT/'docs/public/labs/99-image-text-alignment'
    public.mkdir(parents=True,exist_ok=True)
    for item in dataset['images']:
        if item['view']!='center':continue
        verify(input_manifest[item['file']],inputs)
        source=inputs/item['file'];destination=public/source.name
        with destination.open('xb') as stream:stream.write(source.read_bytes())
        caption=next(c for c in dataset['captions'] if c['concept_id']==item['concept_id'])
        materials.append(dict(image_id=item['image_id'],src='/labs/99-image-text-alignment/'+source.name,
                              caption=caption['text'],translation=caption['translation'],
                              original=identity(source),published_copy=identity(destination)))
    save(OUT,dict(scope='saved authored vector traces; images are separate original input materials, not their encoded vectors',
                  modes=modes,cases=cases,materials=materials,source_report=identity(RUN/'report.json')))
    save(REPORT,dict(status='exported_verified_saved_traces',data=identity(OUT),case_count=len(cases),
                     mode_routes={k:len(v) for k,v in modes.items()},images_copied=len(materials),
                     image_identities=[v['published_copy'] for v in materials],
                     sources=[v['source'] for v in cases.values()],no_new_model_or_lab_execution=True))
    print(json.dumps(read(REPORT),ensure_ascii=False))


if __name__=='__main__':main()
