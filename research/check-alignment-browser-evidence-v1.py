"""Verify saved UI observations cover intended cases and retain source identities."""
from pathlib import Path
import hashlib
import json
import math
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'research/alignment-browser-v1'
OUT=ROOT/'research/alignment-browser-evidence-check-v1.json'


def read(p):return json.loads(p.read_text(encoding='utf-8'))
def identity(p):
    b=p.read_bytes()
    return dict(path=p.relative_to(ROOT).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())


def main():
    if OUT.exists():raise RuntimeError('preserve old check')
    expected=read(ROOT/'docs/.vitepress/theme/data/alignment-examples.json')
    observed=read(BASE/'browser-checks.json')
    matrix_keys=set();pair_keys=set()
    for item in observed['matrices']:
        mode,cid,metric=item['mode'],item['cid'],item['metric']
        key=(mode,cid,metric)
        assert key not in matrix_keys;matrix_keys.add(key)
        assert cid in expected['modes'][mode]
        f=expected['cases'][cid]['full']
        target=f['gradient']['logits'] if metric=='gradient' else f[metric]
        rows=item['observed']['rows']
        assert len(rows)==len(target) and all(len(a)==len(b) for a,b in zip(rows,target))
        for r,row in enumerate(rows):
            for c,cell in enumerate(row):
                assert abs(float(cell['value'])-target[r][c])<=0.000500001
                assert cell['relation']==('忽略' if f['ignored'][r][c] else '正对' if f['positive'][r][c] else '负对')
    for item in observed['pairs']:
        mode,cid,r,c=item['mode'],item['cid'],item['r'],item['c']
        key=(mode,cid,r,c)
        assert key not in pair_keys;pair_keys.add(key)
        f=expected['cases'][cid]['full']
        fields={'cosine':'cosine','logit':'logits','row-probability':'row_probability','column-probability':'column_probability','sigmoid-probability':'sigmoid_probability'}
        for label,field in fields.items():assert abs(float(item['detail'][label])-f[field][r][c])<=0.000000500001
        if f['gradient'] is None:assert item['detail']['logit-gradient']=='不计算'
        else:assert abs(float(item['detail']['logit-gradient'])-f['gradient']['logits'][r][c])<=0.000000500001
    required_matrices=set();required_pairs=set()
    for mode,ids in expected['modes'].items():
        for cid in ids:
            f=expected['cases'][cid]['full']
            metrics=['cosine','logits','row_probability','column_probability','sigmoid_probability']+(['gradient'] if f['gradient'] else [])
            required_matrices.update((mode,cid,m) for m in metrics)
            required_pairs.update((mode,cid,r,c) for r in range(f['shape'][0]) for c in range(f['shape'][1]))
    assert matrix_keys==required_matrices and pair_keys==required_pairs
    block_keys={(v['cid'],v['index']) for v in observed['blocks']}
    required_blocks={(cid,i) for cid in expected['modes']['blocks'] for i in range(len(expected['cases'][cid]['blocks']))}
    assert block_keys==required_blocks and len(block_keys)==len(observed['blocks'])
    for v in observed['blocks']:
        b=expected['cases'][v['cid']]['blocks'][v['index']]
        assert v['highlighted']==b['pairs']
        assert f"{b['pairs']}个pair · {b['positives']}个正对 · {b['ignored']}个忽略" in v['observed']
    for layout in observed['layouts']:
        assert layout['width'][0]==layout['width'][1] and layout['mathCount']==252 and layout['badMath']==0
        answers=layout['answers']
        assert len(answers)==6 and all(v['open'] if isinstance(v,dict) else v for v in answers)
    interactions={v['kind']:v for v in observed['interactions']}
    for name,count in [('desktop-horizontal-scroll',3),('mobile-horizontal-scroll',25)]:
        v=interactions[name]['observed'];assert len(v)==count and all(item['left']>0 for item in v)
    resume=interactions['reading-position'];delta=abs(resume['before']['scrollY']-resume['after']['scrollY'])
    assert delta<2 and '#' not in resume['before']['url']
    assert len(interactions['title-search']['results'])==16
    assert read(BASE/'console.json')==[]
    copy=json.loads((BASE/'pair-clipboard-keyboard.txt').read_text(encoding='utf-8'))
    f=expected['cases']['C02']['full']
    assert copy['case_id']=='C02' and copy['image_id']=='i0' and copy['text_id']=='t2'
    for name,field in [('cosine','cosine'),('logit','logits'),('row_probability','row_probability'),('column_probability','column_probability'),('sigmoid_probability','sigmoid_probability')]:assert copy[name]==f[field][0][2]
    assert copy['logit_gradient']==f['gradient']['logits'][0][2]
    text=(ROOT/'docs/zh-cn/course/16-multimodal/image-text-alignment.md').read_text(encoding='utf-8')
    block=text.split('```python\n',1)[1].split('```',1)[0].rstrip('\n')
    clipboard=(BASE/'python-clipboard.txt').read_text(encoding='utf-8')
    assert block==clipboard and len(clipboard)==695
    screenshots=[]
    for file in sorted(BASE.glob('*.jpg')):
        with Image.open(file) as img:
            img.verify()
        with Image.open(file) as img:screenshots.append(dict(identity=identity(file),format=img.format,size=list(img.size)))
    result=dict(status='saved_browser_evidence_verified',data=identity(ROOT/'docs/.vitepress/theme/data/alignment-examples.json'),
                observations=identity(BASE/'browser-checks.json'),matrices=len(matrix_keys),pair_details=len(pair_keys),blocks=len(block_keys),
                unique_cases=len(expected['cases']),screenshots=screenshots,python_clipboard_characters=len(clipboard),
                resume_scroll_delta=delta,scope='checks saved observations only; original interactions used cua_repl; no new browser or model run')
    with OUT.open('x',encoding='utf-8',newline='\n') as stream:json.dump(result,stream,ensure_ascii=False,indent=2);stream.write('\n')
    print(json.dumps({k:result[k] for k in ['status','matrices','pair_details','blocks','resume_scroll_delta']},ensure_ascii=False))


if __name__=='__main__':main()
