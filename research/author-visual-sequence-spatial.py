"""Independent coordinate declarations for Lab98, before processor/freeze exists."""
from fractions import Fraction
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/'labs/98-visual-sequence'


def main():
    assert not (LAB/'input-freeze.json').exists() and not (LAB/'pipeline.py').exists()
    target=LAB/'spatial-expectations.json'
    if target.exists():raise RuntimeError('preserve spatial declarations')
    cases=json.loads((LAB/'cases.json').read_bytes())
    sources={s['id']:s for s in json.loads((LAB/'sources.json').read_bytes())}
    positive={c['case_id'] for c in json.loads((LAB/'expectations.json').read_bytes())['cases'] if c['status']=='completed'}
    rows=[]
    for case in cases:
        if case['kind']!='vision' or case['case_id'] not in positive:continue
        source=json.loads((LAB/sources[case['input_id']]['path']).read_bytes());p=case['params'];ph,pw=p['patch'];images=[]
        for raw in source['images']:
            h,w=(len(raw[0]),len(raw[0][0])) if source['layout']=='CHW' else (len(raw),len(raw[0]))
            if p['boundary']=='valid':oh,ow=(h//ph)*ph,(w//pw)*pw
            elif p['boundary']=='pad':oh,ow=((h+ph-1)//ph)*ph,((w+pw-1)//pw)*pw
            elif p['boundary']=='canvas':oh,ow=p['canvas']
            else:oh,ow=h,w
            bitmap=[[y<h and x<w for x in range(ow)] for y in range(oh)]
            discarded=[]
            if ow<w:discarded.append([ow,0,w,min(h,oh)])
            if oh<h:discarded.append([0,oh,w,h])
            source_positions=[[[y,x] if y<h and x<w else None for x in range(ow)] for y in range(oh)]
            images.append(dict(pixel_valid=bitmap,canvas_to_source_yx=source_positions,discarded_source_boxes_xyxy=discarded,
                               input_axes=source['layout'],logical_hwc_shape=[h,w,3],canvas_hwc_shape=[oh,ow,3],
                               structured_patch_shape=[oh//ph,ow//pw,ph,pw,3],patch_matrix_shape=[(oh//ph)*(ow//pw),ph*pw*3],
                               valid_input_pixels_retained=sum(map(sum,bitmap)),padding_pixels=oh*ow-sum(map(sum,bitmap))))
        rows.append(dict(case_id=case['case_id'],images=images))
    report=dict(origin='direct coordinate arithmetic over declared source sizes; no NumPy or runtime output',cases=rows,
                coordinate_convention='source lookup y,x; discarded boxes x0,y0,x1,y1 with half-open edges',
                author_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    with target.open('x',encoding='utf-8') as f:json.dump(report,f,ensure_ascii=False,indent=2);f.write('\n')
    print(json.dumps(dict(vision_cases=len(rows),images=sum(len(r['images']) for r in rows),bytes=target.stat().st_size,sha256=hashlib.sha256(target.read_bytes()).hexdigest())))


if __name__=='__main__':main()
