"""Recreate the reader source for the reviewed version, without a checkout or backup pack."""
from importlib import import_module
from pathlib import Path
import sys
from part17_reader_zip import digest,read

segments=import_module('reader-scores-20261231-segments')
edition=segments.edition
git,trial=edition.git,edition.trial
SELF=Path(__file__).resolve()


def verify(work,prepare=False):
    receipt=read(segments.RECEIPT)
    update=receipt['update']
    plan=read(segments.OUTPUT)
    assert receipt['released'] and not receipt['uploaded'] and receipt['build']['source']==plan['reader']
    assert receipt['build']['manifest']==read(segments.TREE)['manifest']
    assert digest(segments.RECEIPT)=='95c3cae7aefc89b7fa3d541680ce47311b12d485c46a366154c958ec6691408b'
    assert digest(segments.OUTPUT)=='b82eeb76b1af186ccb613dd057ae8a8e9fb5da5a554b88739416dbe169b2622a'
    segments.check(plan,update)
    assert len(plan['segments'])==16
    if prepare:
        view,repo=edition.restore(work)
        if not (work/'score-history.json').exists():
            edition.append(view,repo)
    view,repo=edition.base.reopen(work)
    assert not git(repo,'remote') and not git(repo,'for-each-ref')
    header=read(work/'score-history.json')
    assert header=={k:update[k] for k in header}
    assert read(work/'screened.json')==receipt['recovery']
    assert header['program']==digest(edition.SELF)
    assert git(repo,'rev-parse',plan['reader']+'^{tree}').decode().strip()==plan['tree']
    objects=edition.run.p.repo.reachable(repo,plan['reader'])
    assert trial.summary(objects)==plan['reachable'] and len(objects)==plan['objects']
    blocked,_=edition.run.h.verify.verify()
    assert not blocked&objects and len(blocked)==34
    return repo,plan,objects


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    edition.run.h.b.repo.last.shell()
    repo,plan,objects=verify(Path(sys.argv[1]).resolve(strict=True),prepare=True)
    print('source verified',plan['reader'],len(objects),flush=True)
