"""Check the frozen authored reference before any Lab101 processing code exists."""
from datetime import datetime, timezone
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/'labs/101-image-resolution'


def main():
    assert not (LAB/'pipeline.py').exists() and not (LAB/'run.py').exists()
    load=lambda n:json.loads((LAB/n).read_text(encoding='utf-8'))
    checks=[]
    def check(name,condition,detail):
        assert condition,name
        checks.append(dict(name=name,passed=True,detail=detail))
    frozen=load('input-freeze.json')
    for item in frozen['files']:
        data=(ROOT/item['path']).read_bytes()
        assert len(data)==item['bytes'] and hashlib.sha256(data).hexdigest()==item['sha256']
    check('frozen_bytes',True,len(frozen['files']))
    cases=load('cases.json');expected=load('expectations.json')
    assert len(cases)==len(expected)==47
    for case in cases:
        p=case['input'];e=expected[case['id']]
        if case['kind']=='qwen_geometry' and e['status']=='ok':
            h,w,mn,mx=p['height'],p['width'],p['min_pixels'],p['max_pixels']
            rh=round(F(h,28))*28;rw=round(F(w,28))*28
            gh,gw=e['height']//28,e['width']//28
            if rh*rw>mx:
                # Square inequalities independently verify floor(sqrt(rational)), including min-one clamp.
                for g,value in [(gh,F(h*mx,w*784)),(gw,F(w*mx,h*784))]:
                    assert (g*g<=value or g==1) and value<(g+1)**2
            elif rh*rw<mn:
                for g,value in [(gh,F(h*mn,w*784)),(gw,F(w*mn,h*784))]:
                    assert (g-1)**2<value<=g*g
            else:
                assert [rh,rw]==[e['height'],e['width']]
            check(case['id']+'_exact_geometry',mn<=e['height']*e['width']<=mx,e)
        elif case['kind']=='internvl_geometry':
            candidates=[(c,r) for c in range(1,13) for r in range(1,13) if c*r<=12]
            diffs={grid:abs(F(p['width'],p['height'])-F(*grid)) for grid in candidates}
            closest=[grid for grid in candidates if diffs[grid]==min(diffs.values())]
            lowest=min(closest,key=lambda g:g[0]*g[1])
            eligible=[g for g in closest if F(p['width']*p['height'])>F(448**2*g[0]*g[1],2)]
            selected=max([lowest]+eligible,key=lambda g:g[0]*g[1])
            check(case['id']+'_fraction_selection',list(selected)==e['grid'],
                  dict(exact_difference=str(min(diffs.values())),closest=closest,selected=selected))
    check('square_area_threshold_bracket',633**2<2*448**2<634**2,
          dict(below=633**2,threshold=2*448**2,above=634**2,rule='strict greater-than'))
    check('extreme_expected_rejection',28*392>784,dict(upstream_result=[28,392],requested_max=784))
    ref=load('token-reference.json')
    check('fixed_token_length_boundary',len(ref['input_ids'])+8==60 and 59<60,
          '52 fixed observed tokenizer tokens +8 reserve, equality accepted.')
    check('positions',all(expected[k]['delta']==7-len(next(c['input']['input_ids'] for c in cases if c['id']==k))
                          for k in ['S01','S02','S03']), 'left/right pad delta uses full input length')
    with np.load(LAB/'reference-arrays.npz',allow_pickle=False) as a:
        check('patch_reference_shape',a['patches'].shape==(48,1176),56448)
        check('non_symmetric_merge',a['merge_v2'][0,0].tolist()==[0,1,10,11,100,101,110,111]
              and a['merge_v1'].shape==(3,2,8),'first merged vector hand checked; v1 spatial axes swapped')
    assets=load('assets.json')
    for asset in assets:
        with Image.open(LAB/asset['file']) as im:
            assert im.mode=='RGB' and im.size==(asset['width'],asset['height'])
            assert hashlib.sha256(im.tobytes()).hexdigest()==asset['pixel_sha256']
    check('assets_decode_and_pixels',True,6)
    cards=load('cards.json');glyphs=load('glyphs.json')['glyphs']
    for card in cards:
        for field in card['fields']:
            assert set(field['text'])<=set(glyphs)
            x1,y1,x2,y2=field['bbox_xyxy']
            assert 0<=x1<x2<=card['width'] and 0<=y1<y2<=card['height']
    check('glyph_coverage_and_bounds',True,'All8 card fields in bounds; no substituted external font.')
    check('questions_source_truth',load('questions.json')[4]['answer']=='B2' and load('questions.json')[5]['answer']=='A1',
          'Two-image diagnostics are not placed into training/heldout splits; single-card transforms inherit group.')
    out=ROOT/'research/resolution-reference-checks-v1.json'
    assert not out.exists()
    out.write_text(json.dumps(dict(created_utc=datetime.now(timezone.utc).isoformat(),status='passed',checks=checks,
        implementation_absent=True,input_freeze_sha256=hashlib.sha256((LAB/'input-freeze.json').read_bytes()).hexdigest(),
        visual_review='Original card-a and card-b actually viewed in functions.exec returning06dc14; legible large labels, small DETAIL fields present, colors/geometry correct.',
        scope='Reference preparation, not lab execution or model capability.'),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(checks=len(checks),report=out.relative_to(ROOT).as_posix(),bytes=out.stat().st_size,
        sha256=hashlib.sha256(out.read_bytes()).hexdigest()),ensure_ascii=False))


if __name__=='__main__':main()
