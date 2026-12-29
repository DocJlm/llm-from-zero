"""Check the first seven review records and rendered internal links, without unpacking ZIPs."""
from importlib import import_module
from part10_audit import BASE
from part11_proof import *
from unittest.mock import patch
from collections import Counter
if not __debug__:raise ValueError("Enable assertions")
version='8ce1ae33f0c39166f175e8c3209f4d456b8b71ed'
inputs={}
tests=set()
counts=Counter()
used=set()
for i in range(7):
 stem='part14'+chr(97+i)+'-goals-20261230'
 audit=import_module(stem+'-check')
 prefix=HERE.relative_to(ROOT).as_posix()+'/'+stem
 tests.update(audit.TESTS)
 page=read(HERE/(stem+'-site.json'))
 assert not page['errors'] and page['released'] and not page['uploaded']
 assert all(v[2]==1401+i and v[-1]==0 for v in page['visits'])
 text=(HERE/(stem+'.md')).read_text('utf8')
 counts.update(goals=sum(s.startswith('| [') for s in text.splitlines()),visits=len(page['visits']),states=len(page['states']),links=len(page['links']))
 for k,v in page['inputs'].items():
    assert inputs.setdefault(k,v)==v
    assert digest(ROOT/k)==v
 for ext in ['-site.json','-site.js','-labs.json','-check.py','.md']:used.add(prefix+ext)
assert len(inputs)==78 and len(tests)==12 and counts==dict(goals=44,visits=28,states=844,links=14)
with patch.object(BASE,'REVISION',version):
 frozen=dict(BASE.frozen_files(set(inputs)|used))
assert all(sha(data)==digest(ROOT/k) for k,data in frozen.items())
print(counts,len(frozen),len(inputs),len(tests))
fingerprint=sha(''.join(f'{digest(ROOT/k)}  {k}\n' for k in sorted(frozen)).encode())
assert fingerprint=='dd82c1762c9f11897bcd51d8416afbd9c73fe851188512fc8ec7e5d20c22b5c5'
print(fingerprint,flush=True)
subprocess.run(['node',str(Path(__file__).with_suffix('.mjs'))],cwd=ROOT,check=True)
if '--node' in sys.argv:
    subprocess.run(['node','--test','--test-concurrency=2',*sorted(tests)],cwd=ROOT,check=True)
