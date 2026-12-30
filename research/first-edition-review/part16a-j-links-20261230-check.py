"""Check ten multimodal lessons and their seven reader archives using the pinned Git snapshot."""
from importlib import import_module
from part10_audit import BASE
from part11_proof import *
from unittest.mock import patch
from collections import Counter

if not __debug__:raise ValueError('Enable assertions')
version='5c6673708c7207146d3131cf0872b852947f407b'
prior='c680eb0f2d95c941cf928b77750b21617565b3be'
catalog='docs/.vitepress/theme/data/catalog.json'
clock='docs/.vitepress/theme/components/SpeechClockRun.vue'
old={k:git(prior,k) for k in (catalog,clock)}
changed=[(a['order'],[k for k in set(a)|set(b) if a.get(k)!=b.get(k)]) for a,b in zip(
    json.loads(old[catalog]),read(ROOT/catalog),strict=True) if a!=b]
assert changed==[(1609,['sources'])]
previous=Counter()
archives=Counter()
versions={}
inputs={}
used=set()
tests=set()
counts=Counter()
for i in range(10):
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
    lab=read(HERE/(stem+'-labs.json'))
    for obj in (lab['archive'],lab.get('extra')):
        if not obj:continue
        name=obj['path']
        archives[name]+=1
        assert versions.setdefault(name,obj)==obj
    for k,v in page['inputs'].items():
        current=digest(ROOT/k)
        if v!=current:
            assert (k==catalog and i<8 or k==clock and i==7) and v==sha(old[k])
            previous[k]+=1
        assert inputs.setdefault(k,current)==current
    for ext in ['-site.json','-site.js','-labs.json','-check.py','.md']:used.add(prefix+ext)
    if '--individual' in sys.argv:
        # Replay each lesson against its own revision. The final pass below
        # compares the current versions of both shared files to the index as well.
        from part10_audit import verify
        original=BASE.frozen_files
        def lesson_files(names):
            allowed={catalog,clock} if i==7 else {catalog} if i<8 else set()
            assert allowed<=names and BASE.REVISION==audit.REV
            yield from original(names-allowed)
            for k in allowed:
                blob=git(audit.REV,k)
                assert blob==old[k] and sha(blob)==page['inputs'][k]
                yield k,blob
        with patch.object(BASE,'frozen_files',lesson_files),patch.object(sys,'argv',[sys.argv[0]]):
            verify(HERE/(stem+'-check.py'),audit.REV,[1601+i],audit.TESTS,audit.check)
assert previous=={catalog:8,clock:1}
for replay in ['vision','connector','resolution','instruction','speech','playback']:
    used.add(f'research/first-edition-review/part16-{replay}-replay-20261230.md')
for k,obj in versions.items():
    b=git(version,k)
    assert sha(b)==obj['sha256'] and len(b)==obj['bytes']
print(counts,len(inputs),len(tests),len(set(inputs)|used),archives,flush=True)

assert len(inputs)==274 and len(tests)==21
assert counts==dict(goals=69,visits=40,states=7836,links=26)
assert sorted(archives.values())==[1,1,2,2,2,2,3]
with patch.object(BASE,'REVISION',version):
    frozen=dict(BASE.frozen_files(set(inputs)|used|tests))
assert all(sha(data)==digest(ROOT/k) for k,data in frozen.items())
fingerprint=sha(''.join(f'{digest(ROOT/k)}  {k}\n' for k in sorted(frozen)).encode())
print(len(frozen),fingerprint,flush=True)
assert len(frozen)==318 and fingerprint=='52fdd82c7ab5688a3156f5ca34ae9985aec5b7d1f8a66e523b7abc715e6df692'
subprocess.run(['node',str(Path(__file__).with_suffix('.mjs'))],cwd=ROOT,check=True)
if '--node' in sys.argv:
    subprocess.run(['node','--test','--test-concurrency=2','--test-reporter=tap',*sorted(tests)],cwd=ROOT,check=True)
