"""Run the same two Node tests in three fresh spaces: original, deliberately stale and corrected."""
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import sys
from relocation_inputs import ROOT,PUBLIC,HERE,save,checksum
import reader_lab92_chain as chain

lab=import_module('zero-recall-20261227')
SELF=Path(__file__).resolve()
TEST=ROOT/'tests/lab92-record-links.test.mjs'


def evaluate(root,expected):
    result=subprocess.run(['node','--test',str(TEST)],cwd=root,capture_output=True,
                          encoding='utf8',timeout=60)
    if result.returncode!=expected:raise RuntimeError(result.stdout[:800],result.stderr[:200])
    ok=result.stdout.splitlines()
    assert '# tests 2' in ok
    if expected:
        assert '# fail 1' in ok and '# pass 1' in ok,result.stdout[:950]
        assert 'digest: '+chain.LEAF in result.stdout and 'not ok 1' in result.stdout
    else:
        assert '# pass 2' in ok and '# fail 0' in ok
    return dict(exit=result.returncode,passes=2-expected,failedReference=chain.LEAF if expected else None)


def run(base):
    data=dict(program=checksum(SELF),test=checksum(TEST),zip=lab.PIN,node=subprocess.check_output(
        ['node','--version']).decode().strip())
    data['author']=evaluate(ROOT,0)
    with TemporaryDirectory(dir=base,prefix='links-92-') as work:
        tree=Path(work)
        originals=lab.extract(tree)
        data['download']=evaluate(tree,0)
        with TemporaryDirectory(dir=base,prefix='before-92-') as changed:
            import shutil
            bad=Path(changed)
            for name in ['labs/91-grounded-answers/',chain.B,'labs/90-fusion-reranking/','research/']:
                shutil.copytree(tree/name,bad/name)
            for name in chain.PATHS:
                assert (bad/name).resolve().is_relative_to(bad)
                (bad/name).write_bytes((ROOT/name).read_bytes())
            data['beforeRepair']=evaluate(bad,1)
            old={k:(ROOT/k).read_bytes() for k in chain.PATHS+[chain.LEAF]}
            candidate={k:(bad/k).read_bytes() for k in old}
            revised,_=chain.reconcile(old,candidate,chain.archived(PUBLIC/chain.ARCHIVE))
            for name,raw in revised.items():(bad/name).write_bytes(raw)
            data['afterRepair']=evaluate(bad,0)
        assert not bad.exists()
        assert {p.relative_to(tree).as_posix().casefold():checksum(p) for p in tree.rglob('*') if p.is_file()}==originals
    assert not tree.exists()
    return data


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    r=run(Path(sys.argv[1]).resolve(strict=True))
    print(r)
    save(SELF.with_suffix('.json'),r)
