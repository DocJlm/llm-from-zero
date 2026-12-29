"""Check the first three image lessons and their shared reader archive using the pinned Git snapshot."""
from importlib import import_module
from part10_audit import BASE
from part11_proof import *
from unittest.mock import patch
from collections import Counter

if not __debug__:raise ValueError('Enable assertions')
version='5b278b63120e339c0948cdc8ee51815b635b0448'
inputs={}
used=set()
tests=set()
counts=Counter()
for i in range(3):
    stem='part16'+chr(97+i)+'-goals-20261230'
    audit=import_module(stem+'-check')
    prefix=HERE.relative_to(ROOT).as_posix()+'/'+stem
    tests.update(audit.TESTS)
    page=read(HERE/(stem+'-site.json'))
    assert not page['errors'] and page['released'] and not page['uploaded']
    assert all(v[2]==1601+i and v[-1]==0 for v in page['visits'])
    text=(HERE/(stem+'.md')).read_text('utf8')
    counts.update(goals=sum(s.startswith('| [') for s in text.splitlines()),visits=len(page['visits']),
                  states=len(page['states']),links=len(page['links']))
    for k,v in page['inputs'].items():
        assert inputs.setdefault(k,v)==v and digest(ROOT/k)==v
    for ext in ['-site.json','-site.js','-labs.json','-check.py','.md']:used.add(prefix+ext)
    if '--individual' in sys.argv:
        subprocess.run([sys.executable,'-B','-X','utf8',str(HERE/(stem+'-check.py'))],cwd=ROOT,check=True)
used.add('research/first-edition-review/part16-vision-replay-20261230.md')
print(counts,len(inputs),len(tests),len(set(inputs)|used),flush=True)

assert len(inputs)==91 and len(tests)==9
assert counts==dict(goals=20,visits=12,states=1976,links=6)
with patch.object(BASE,'REVISION',version):
    frozen=dict(BASE.frozen_files(set(inputs)|used))
assert len(frozen)==101 and all(sha(data)==digest(ROOT/k) for k,data in frozen.items())
fingerprint=sha(''.join(f'{digest(ROOT/k)}  {k}\n' for k in sorted(frozen)).encode())
assert fingerprint=='e556e01661fd0e827314fc984e20d713582883530d26e5c207e15effc3a7993c'
print(fingerprint,flush=True)
subprocess.run(['node',str(Path(__file__).with_suffix('.mjs'))],cwd=ROOT,check=True)
if '--node' in sys.argv:
    subprocess.run(['node','--test','--test-concurrency=2','--test-reporter=tap',*sorted(tests)],cwd=ROOT,check=True)
