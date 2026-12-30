"""Recreate the checked edition history with no checkout or remote, for local inspections."""
from contextlib import contextmanager
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import time
from part17_reader_zip import ROOT,HERE,digest,read,write

SELF=Path(__file__).resolve()
last=import_module('reader-seventeen-20261230-resume')
prior=last.driver
git,h,p,trial=last.git,last.h,last.p,last.trial
edition=read(prior.SELF.with_suffix('.json'))
TIP=edition['replay']['reader']
assert TIP=='314ca06e4ea11296279d1b04f22b9d3644fdbbd6'
assert edition['released'] and not edition['uploaded']
assert edition['program']==digest(prior.SELF) and edition['replay']['program']==digest(last.SELF)


def verify(view):
    assert view.name=='view.git' and not view.is_relative_to(ROOT)
    assert git(view,'rev-parse','--is-bare-repository').strip()==b'true' and not git(view,'remote')
    assert git(view,'rev-parse','HEAD').decode().strip()==TIP
    assert git(view,'rev-parse',TIP+'^{tree}').decode().strip()==edition['replay']['tree']
    assert not git(view,'ls-files')


@contextmanager
def restored(recipe):
    if not __debug__:raise ValueError('Enable assertions')
    assert not recipe.is_relative_to(ROOT)
    assert digest(recipe)==prior.base.source.PREVIOUS['privateInput']
    original=prior.old['integrity']
    assert original['driver']==digest(prior.base.SELF) and original['independent'] and original['strict']
    with TemporaryDirectory(dir=recipe.parent,prefix='reader-objects-') as folder:
        work=Path(folder).resolve(strict=True)
        print(work.name,flush=True)
        prior.base.prepare(recipe,work)
        start=read(work/'source.json')
        assert all(original[k]==v for k,v in start.items())
        view=work/'view.git'
        with h.source_only(view):
            assert trial.summary(p.repo.reachable(view,start['candidate']))==original['reachable']
            write(work/'base-ok.json',dict(base=start['candidate'],pin=prior.earlier.PIN,program=digest(prior.earlier.driver.SELF)))
            prior.earlier.project(work)
            update=read(work/'update.json')
            assert update==prior.prior
            (work/'update.json').rename(work/'previous.json')
            current=update['candidate']
            git(view,'update-ref','refs/heads/candidate',current,original['candidate'])
            assert trial.summary(p.repo.reachable(view,current))==update['reachable']
            for proc,record in [(prior.resume,prior.eight),(prior.ten,prior.latest),(last,edition)]:
                result=proc.replay(view,record)
                assert result==record['replay']
                git(view,'update-ref','refs/heads/candidate',result['reader'],current)
                current=result['reader']
                print('matched',current,flush=True)
            verify(view)
            assert trial.summary(p.repo.reachable(view,TIP))==edition['replay']['reachable']
            yield view
            verify(view)
        assert not (view/'objects/info/alternates').exists()
        sizes=[f.stat().st_size for f in work.rglob('*') if f.is_file()]
        print('closing',len(sizes),sum(sizes),flush=True)
    assert not work.exists()
    print('released',flush=True)


def reopen(work):
    work=work.resolve(strict=True)
    assert work.name.startswith('reader-objects-') and not work.is_relative_to(ROOT)
    assert digest(work.parent/'reader-e99be2bb4-recipe.json')==prior.base.source.PREVIOUS['privateInput']
    assert read(work/'ready.json')==dict(program=digest(SELF),tip=TIP)
    verify(work/'view.git')
    return work/'view.git'


if __name__=='__main__':
    h.b.repo.last.shell()
    with restored(Path(sys.argv[1]).resolve(strict=True)) as view:
        if '--hold' in sys.argv:
            write(view.parent/'ready.json',dict(program=digest(SELF),tip=TIP))
            end=time.monotonic()+9000
            while not (view.parent/'done').exists():
                if time.monotonic()>end:raise TimeoutError('review period expired')
                time.sleep(2)
