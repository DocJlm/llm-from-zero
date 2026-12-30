"""Rebuild a verified reader base once. Keep only one short-lived, local object view."""
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
import sys
import time
from part17_reader_zip import ROOT,HERE,read,write,digest

SELF=Path(__file__).resolve()
PIN='c987d2f06615b6e452a622bc940e21affb74218a'
base=import_module('reader-standalone-20261228')
old=read(base.SELF.with_suffix('.json'))
prev,git,h,trial,p=base.prev,base.git,base.h,base.trial,base.p
earlier=import_module('reader-update-20261229-delta')
record=read(earlier.driver.SELF.with_suffix('.json'))
prior=record['update']
assert record['released'] and record['program']==digest(earlier.driver.SELF)
assert prior['private']==earlier.PIN and prior['program']==digest(earlier.SELF)


resume=import_module('reader-eight-20261229-resume')
eight=read(resume.driver.SELF.with_suffix('.json'))
assert eight['released'] and eight['replay']['program']==digest(resume.SELF)
assert eight['replay']['reader']==eight['link']['reader']


ten=import_module('reader-ten-20261229-resume')
latest=read(ten.driver.SELF.with_suffix('.json'))
assert latest['released'] and latest['replay']['program']==digest(ten.SELF)
assert latest['replay']['reader']==latest['correction']['reader']


def directory(path):
    work=Path(path).resolve(strict=True)
    assert work.name.startswith('reader-17-') and not work.is_relative_to(ROOT)
    assert digest(work.parent/'reader-e99be2bb4-recipe.json')==base.source.PREVIOUS['privateInput']
    return work


def run(config):
    assert not config.is_relative_to(ROOT)
    assert digest(config)==base.source.PREVIOUS['privateInput']
    assert git(ROOT,'rev-parse','HEAD').strip().decode()==PIN
    assert shutil.disk_usage(config.parent).free>6_000_000_000
    original=old['integrity']
    assert original['driver']==digest(base.SELF) and original['independent'] and original['strict'] and old['released']
    assert not SELF.with_suffix('.json').exists()
    with TemporaryDirectory(dir=config.parent,prefix='reader-17-') as name:
        work=directory(name)
        print(work.name,flush=True)
        base.prepare(config,work)
        start=read(work/'source.json')
        assert all(original[k]==v for k,v in start.items())
        view=work/'view.git'
        with h.source_only(view):
            assert trial.summary(p.repo.reachable(view,start['candidate']))==original['reachable']
            write(work/'base-ok.json',dict(base=start['candidate'],pin=earlier.PIN,program=digest(earlier.driver.SELF)))
            earlier.project(work)
            start=read(work/'update.json')
            assert start==prior
            (work/'update.json').rename(work/'previous.json')
            git(view,'update-ref','refs/heads/candidate',start['candidate'],original['candidate'])
            assert trial.summary(p.repo.reachable(view,start['candidate']))==prior['reachable']
            print('replaying 24 commits',start['candidate'],flush=True)
            replayed=resume.replay(view,eight)
            assert replayed==eight['replay']
            git(view,'update-ref','refs/heads/candidate',replayed['reader'],start['candidate'])
            assert not git(view,'remote') and trial.summary(p.repo.reachable(view,replayed['reader']))==replayed['reachable']
            print('rebuilding the tenth part reader',flush=True)
            prior_ten=ten.replay(view,latest)
            assert prior_ten==latest['replay']
            git(view,'update-ref','refs/heads/candidate',prior_ten['reader'],replayed['reader'])
            replayed=prior_ten
            assert not git(view,'remote')
            write(work/'verified.json',dict(base=replayed['reader'],pin=PIN,program=digest(SELF),replay=replayed))
            print('verified base',replayed['reader'],flush=True)
            deadline=time.monotonic()+9000
            while not (work/'complete.json').exists():
                if time.monotonic()>=deadline or (work/'stop-review').exists():
                    raise RuntimeError('Temporary review ended before verification')
                time.sleep(2)
            result=read(work/'complete.json')
            assert result['program']==digest(SELF) and result['update']['private']==PIN
            assert result['update']['start']==replayed['reader'] and result['borrowedBase']
            assert not result['fullIndependent'] and not result['uploaded']
        assert not (view/'objects/info/alternates').exists()
        sizes=[f.stat().st_size for f in work.rglob('*') if f.is_file()]
        print('closing temporary reader',len(sizes),sum(sizes),flush=True)
    assert not work.exists()
    write(SELF.with_suffix('.json'),dict(**result,released=True,removedFiles=len(sizes),removedBytes=sum(sizes)))
    print('released',flush=True)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('Enable assertions')
    h.b.repo.last.shell()
    run(Path(sys.argv[1]).resolve(strict=True))
