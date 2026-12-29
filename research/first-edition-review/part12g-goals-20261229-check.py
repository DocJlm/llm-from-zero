"""Match 1207 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='b2c9f02121e9f11ebfbf86639dbf87d836acb1d2'
STEM='research/first-edition-review/part12g-goals-20261229'
TESTS=["tests/tile-owner.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert all(sha(z.read('training-systems/'+path))==value for path,value in lab['sources'].items())
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    proof='research/first-edition-review/part12-replay-67-70-20261229'
    assert lab['replay']==sha(files[proof+'.json']) and lab['bundle']==sha(files['research/first-edition-review/part12_bundle.py'])
    replay=json.loads(files[proof+'.json'])
    assert replay['driver']==sha(files[proof+'.py']) and replay['bundle']==lab['bundle'] and replay['released']
    assert lab['archive']==replay['archive'] and lab['pin']==replay['pin']
    assert all(replay['sources'][k]==v for k,v in lab['sources'].items())
    run=replay['runs']['69']
    report=json.loads(z.read('training-systems/labs/69-kernel-tiles/results/reference-v1/report.json'))
    assert run['reference']==sha(json.dumps(report,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode())
    assert run['checks']==27 and run['counts']['valid_outputs_written']==63
    assert lab['notice']==sha(files['docs/public/notices/Triton-MIT.txt']) and len(lab['parsed'])==4
    assert lab['integerReferences']==[[35,-13,20],[4355,-27,30]]
    assert lab['extra']['sha256']=='9e22847126a8ff9d30fc1e77144b4b80fb68956c93e69f4dfb08a7c64a483300'
    from io import BytesIO
    from zipfile import ZipFile
    with ZipFile(BytesIO(files[lab['extra']['path']])) as bundle:
        for name in ('fuse_chain.py','mechanisms.py'):
            path='labs/69-kernel-tiles/'+name
            assert bundle.read('numeric-steps/'+path)==files[path]
    assert len(site['links'])==4 and len(site['states'])==260
    expected=set()
    for i in range(16):
        cuts=f'{i//2:03b}'
        extra=13*(i%2)*(1-int(cuts[1]))
        total=26*(1+cuts.count('1'))+extra
        label=cuts+'/'+str(i%2)
        assert lab['scores'][label]==[26,26*cuts.count('1'),extra,total,total*64//13]
        expected.add(label)
    outputs=[]
    for p,t in enumerate(report['groups'][2]['programs']):
        row,col,items=lab['cases'][f'p{p}']
        assert (row,col)==(t['tile_m'],t['tile_n'])
        for l,(i,j,a,b,terms,write,correct,wrong) in enumerate(items):
            assert t['output_lanes'][l]==dict(row=i,col=j,valid=write)
            assert [a,b]==[i%5,j%7] and terms==[(a+1)*(b-3)*k for k in (1,4,9,0)]
            assert correct==sum(terms) and wrong==correct+terms[0]
            if write:outputs.append(7*i+j)
            expected.add((f'p{p}',l))
    assert sorted(outputs)==list(range(35))
    for width in (320,1280):
        for size in (17,22):
            seen=set()
            for w,px,n,label,*values in site['states']:
                if (w,px)!=(width,size):continue
                assert n==1207
                if label.startswith('p'):
                    lane,got=values
                    i,j,a,b,terms,write,correct,wrong=lab['cases'][label][2][lane]
                    assert got[:3]==[label[1:],f'({i},{j})',str(correct) if write else '不写']
                    assert got[3:7]==[f'读 A 第 {a} 行，B 第 {b} 列',f'{terms[0]} 和 {terms[1]}',f'{terms[2]} 和 0',str(correct)]
                    assert (f'结果会是{wrong}。' in got[7])==write
                    seen.add((label,lane))
                else:
                    assert values==([px==17] if label=='exercise' else [lab['scores'][label]])
                    seen.add(label)
            assert seen==expected|{'exercise'}


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1207],TESTS,check)
