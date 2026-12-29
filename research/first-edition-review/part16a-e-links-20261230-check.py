"""Check the first five image lessons and their shared reader archive using the pinned Git snapshot."""
from importlib import import_module
from part10_audit import BASE
from part11_proof import *
from unittest.mock import patch
from collections import Counter

if not __debug__:raise ValueError('Enable assertions')
version='61c662a391da50f190ca330c481771fe493cb5fd'
inputs={}
used=set()
tests=set()
counts=Counter()
for i in range(5):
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
for replay in ['connector','resolution']:
    used.add(f'research/first-edition-review/part16-{replay}-replay-20261230.md')
print(counts,len(inputs),len(tests),len(set(inputs)|used),flush=True)

assert len(inputs)==156 and len(tests)==11
assert counts==dict(goals=34,visits=20,states=3416,links=10)
with patch.object(BASE,'REVISION',version):
    frozen=dict(BASE.frozen_files(set(inputs)|used))
assert len(frozen)==174 and all(sha(data)==digest(ROOT/k) for k,data in frozen.items())
fingerprint=sha(''.join(f'{digest(ROOT/k)}  {k}\n' for k in sorted(frozen)).encode())
assert fingerprint=='b6326fda4cd27acb2310b837b1198e88fc6c7875381444187955f58cbe3aad80'
print(fingerprint,flush=True)
subprocess.run(['node',str(Path(__file__).with_suffix('.mjs'))],cwd=ROOT,check=True)
if '--node' in sys.argv:
    subprocess.run(['node','--test','--test-concurrency=2','--test-reporter=tap',*sorted(tests)],cwd=ROOT,check=True)
