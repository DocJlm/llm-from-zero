"""Match 1618 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part16_packages import sha,verify

REV='db7fc8795352f204b4ade3f210913b3fe0ec8858'
STEM='research/first-edition-review/part16r-goals-20261230'
TESTS=["tests/evidence-notebook.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    from collections import Counter
    path='research/first-edition-review/part16-evidence-replay-20261230'
    cpu=json.loads(files[path+'.json'])
    assert sha(files[path+'.json'])==lab['cpu'] and sha(files[path+'.py'])==cpu['driver']
    assert cpu['released'] and not cpu['model_loaded'] and cpu['archives']==z
    assert [a['entries'] for a in z]==[5,6,9,37] and len(lab['assets'])==6
    assert [cpu[k] for k in ['sessions','checks','commands','rejected','locators']]==[2,9,26,14,49]
    assert cpu['reason']=='source_stale' and len(cpu['assets'])==4 and lab['pixels']==104000
    assert cpu['transcripts'][4]['matches']==[[23,27]] and cpu['transcripts'][5]['matches']==[]
    expected=dict(exercise=1,command=4,geometry=4,clock=5,citation=5,version=10,receipt=12,counts=6,quote=8)
    counts=Counter()
    seen=set()
    for w,px,k,key,*args in site['states']:
        assert k==1618
        counts[w,px,key]+=1
        if key=='quote':
            clip,j,q,hits=args
            line=lab['scores']['asr'][clip]['transcript']
            assert hits==[f'[{i}, {i+len(q)})' for i in range(len(line)) if line.startswith(q,i)]
        elif key=='version':
            i,j,head,visible,n=args
            assert visible==(i not in (7,8)) and head==('v2' if i>=3 else 'v1')
            assert n==[1,1,2,2,2,2,3,3,3,3][i]
        elif key in ('clock','geometry'):
            i,ok,actual=args
            row=lab['cases'][key][i]
            assert ok==('error' not in row)
            assert actual==(row['result']['source_sample_frames' if key=='clock' else 'source_pixel_cover'] if ok else row['error'])
        elif key=='receipt':
            phase,mode,result=args
            assert result==('committed' if phase=='before_commit' else dict(same='original_receipt',changed='operation_conflict',new_operation='note_revision_conflict',new_note='committed')[mode])
        elif key=='counts':
            n,a,l,s,ok=args
            assert ok==(0<=s<=l<=a<=n)
        seen.add((w,px,key,json.dumps(args)))
    assert counts=={(w,px,k):n for w in (320,1280) for px in (17,22) for k,n in expected.items()}
    assert len(seen)==len(site['states'])==220 and len(site['links'])==8


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1618],TESTS,check)
