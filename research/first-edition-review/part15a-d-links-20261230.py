"""Check Part XV's first four lessons and the cross-lesson C01 evidence using the pinned Git snapshot."""
from importlib import import_module
from part10_audit import BASE
from part11_proof import *
from unittest.mock import patch
from collections import Counter

if not __debug__:raise ValueError('Enable assertions')
version='139dee19e9093cafdea309d08446b89c5d69b448'
inputs={}
used=set()
tests=set()
counts=Counter()
for i in range(4):
    stem='part15'+chr(97+i)+'-goals-20261230'
    audit=import_module(stem+'-check')
    prefix=HERE.relative_to(ROOT).as_posix()+'/'+stem
    tests.update(audit.TESTS)
    page=read(HERE/(stem+'-site.json'))
    assert not page['errors'] and page['released'] and not page['uploaded']
    assert all(v[2]==1501+i and v[-1]==0 for v in page['visits'])
    text=(HERE/(stem+'.md')).read_text('utf8')
    counts.update(goals=sum(s.startswith('| [') for s in text.splitlines()),visits=len(page['visits']),
                  states=len(page['states']),links=len(page['links']))
    for k,v in page['inputs'].items():
        assert inputs.setdefault(k,v)==v and digest(ROOT/k)==v
    for ext in ['-site.json','-site.js','-labs.json','-check.py','.md']:used.add(prefix+ext)
    if '--individual' in sys.argv:
        subprocess.run([sys.executable,'-B','-X','utf8',str(HERE/(stem+'-check.py'))],cwd=ROOT,check=True)
cross='research/first-edition-review/part15a-d-records-20261230'
used.update([cross+'.py',cross+'.json'])
review=read(ROOT/(cross+'.json'))
assert review['driver']==digest(ROOT/(cross+'.py'))
assert review['helper']==digest(HERE/'part11_proof.py')
assert review['released'] and review['synthetic_event']=='stop' and not review['model_execution']
assert review['tasks']==['PROMPT-C01','STRUCT-C01','TOOLS-C01']
assert review['gradient']==review['updated']==4
assert len(review['pages'])==4 and all(inputs[k]==v for k,v in review['pages'].items())
results=review['cases']
assert len(results)==9 and results['T28-run-1']['answer']==results['T01-run-1']['answer']
assert results['T28-run-1']['proposal']!=results['T01-run-1']['proposal']
assert results['T28-run-1']['code']=='answer_evidence_missing'
assert sum(r['business']=='failed' for r in results.values())==2
assert sum(r['run']=='answer_rejected' for r in results.values())==3
for name in 'bcd':
    lab=read(HERE/('part15'+name+'-goals-20261230-labs.json'))
    assert lab['archive']==review['archive']
print(counts,len(inputs),len(tests),len(set(inputs)|used),flush=True)

assert len(inputs)==65 and len(tests)==9
assert counts==dict(goals=22,visits=16,states=848,links=12)
with patch.object(BASE,'REVISION',version):
    frozen=dict(BASE.frozen_files(set(inputs)|used))
assert len(frozen)==79 and all(sha(data)==digest(ROOT/k) for k,data in frozen.items())
fingerprint=sha(''.join(f'{digest(ROOT/k)}  {k}\n' for k in sorted(frozen)).encode())
assert fingerprint=='e764e0235739b5bb34ca9b4b042cd52a79621610f77d2460e38d7567a395a90e'
print(fingerprint,flush=True)
subprocess.run(['node',str(Path(__file__).with_suffix('.mjs'))],cwd=ROOT,check=True)
if '--node' in sys.argv:
    subprocess.run(['node','--test','--test-concurrency=2','--test-reporter=tap',*sorted(tests)],cwd=ROOT,check=True)
