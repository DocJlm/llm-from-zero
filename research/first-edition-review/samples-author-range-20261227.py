"""Check the author range and lab reader with a sparse checkout. No reader history is built."""
from collections import defaultdict
from hashlib import sha256
from importlib import import_module
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from part17_reader_zip import ROOT, HERE, read, write, digest

SELF = Path(__file__).resolve()
A = import_module('chapters-author-range-20261227')
P = A.p
TIP = '565e81ea458b0126c7bae98182e5d3f6881dc18b'
CLI = 'scripts/verify-sample-origins.py'
LESSON = 'labs/SAMPLE_ORIGINS.md'
MARKS = HERE/'sample-origins-20261227.json'


def main():
    prior = read(A.SELF.with_suffix('.json'))
    assert prior['driver'] == digest(A.SELF) and prior['privateEnd'] == A.TIP
    delta = P.history.transitions(P.git(ROOT,*P.history.RAW[:-1],A.BASE+'..'+TIP))
    assert len(delta) == 14 and delta[7][0] == A.TIP
    assert prior['revisions'] == [[rev,len(items)] for rev,items in delta[:8]]
    originals = defaultdict(set)
    latest = {}
    parent = A.BASE
    for rev, changes in delta:
        assert P.git(ROOT,'rev-parse',rev+'^').decode().strip() == parent
        parent = rev
        for path, _, old, mode, oid in changes:
            assert mode == '100644' and oid != P.trial.ZERO and path != P.MANIFEST
            assert latest.get(path,old) == old
            latest[path] = oid
            originals[oid].add(path)
    assert set(latest) == set(P.git(ROOT,'diff','--name-only',A.BASE,TIP).decode().splitlines())
    assert not P.git(ROOT,'diff','--name-only',A.TIP,TIP,'--','docs',P.MANIFEST)
    private = P.prev.source.needles(P.prev.source.contact())
    with TemporaryDirectory(prefix='reader-input-') as folder:
        work = Path(folder)
        assert work.resolve().name.startswith('reader-input-') and not any(work.iterdir())
        blobs, stats = P.trial.delta(work,delta,{},set())
        assert set(blobs) == set(originals) and not stats['field_files']
        assert not read(work/'delta-fields.json')
        changed = {}
        for oid, file in blobs.items():
            raw = file.read_bytes()
            assert not P.prev.source.matched(raw,private)
            if P.trial.identify('blob',raw) != oid:
                assert originals[oid] == {'HANDOFF.md'}
                changed[oid] = digest(file)
        assert stats['new_handoffs'] == len(changed) == 3
        assert all(changed[f['source']] == f['after'] for f in prior['masked'])
        for name in ('README.md',CLI,LESSON):
            assert blobs[latest[name]].read_bytes() == (ROOT/name).read_bytes()
        readme = blobs[latest['README.md']].read_text('utf8')
        assert all(']('+link+')' in readme for link in (LESSON,CLI))
        assert '](../'+CLI+')' in blobs[latest[LESSON]].read_text('utf8')
    assert not work.exists()
    mark = read(MARKS)
    assert mark['reader'] == digest(ROOT/CLI)
    hashes = {}
    for name, check in mark['downloads'].items():
        path = f'docs/public/labs/{name}/{name}.zip'
        assert not (ROOT/path).exists()
        blob = P.git(ROOT,'cat-file','blob',TIP+':'+path)
        assert sha256(blob).hexdigest() == check
        hashes[path] = check
    # The reader uses the live commit. Require its two packages to match the pinned ones.
    rev = P.git(ROOT,'rev-parse','HEAD').decode().strip()
    assert not P.git(ROOT,'diff','--name-only',TIP,rev,'--',CLI,*hashes)
    output = subprocess.check_output([sys.executable,'-I','-S','-B','-X','utf8',CLI],cwd=ROOT)
    assert P.git(ROOT,'rev-parse','HEAD').decode().strip() == rev
    result = sha256(output).hexdigest()
    assert all(e['calls'][0]['stdout'] == result for e in mark['executions'])
    print(output.decode('utf8'),stats,flush=True)
    record = dict(program=digest(SELF),prefix=digest(A.SELF.with_suffix('.json')),
                  baseline=A.BASE,reader=prior['earlierReader'],end=TIP,
                  revisions=[[r,len(items)] for r,items in delta],paths=len(latest),
                  checks=stats,masked=changed,sampleReview=digest(MARKS),
                  downloads=hashes,stdout=result,temporaryRemoved=True,
                  websiteChangedSincePrefix=False,projected=False,uploaded=False)
    dest = SELF.with_suffix('.json')
    if not dest.exists():
        write(dest,record)
    assert read(dest) == record


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    main()
