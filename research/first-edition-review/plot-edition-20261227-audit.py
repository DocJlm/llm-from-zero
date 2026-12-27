"""Bind the frozen history, path, recording and gesture checks to the new isolated root."""
from importlib import import_module
from pathlib import Path
import sys

from part17_reader_zip import HERE, read, digest

OLD='reader-arrows-20261227'
NAME='plot-edition-20261227'
project=import_module(NAME+'-project')


def audit(phase, work, extra):
    module=import_module(OLD+'-'+phase)
    prior=read(HERE/(OLD+'.json'))
    key={'history':'historyScan','files':'sizeAudit','extract':'longZip','sound':'sound','swipe':'swipe'}[phase]
    assert digest(Path(module.__file__))==prior[key]['program']
    project.repo.last.shell()
    if phase in ('history','files'):
        module.project=project
        if phase=='history':
            assert module.trial is project.trial and module.history is project.history
            module.verify(work,*extra)
        else:
            module.check(work)
        return
    driver=import_module(NAME+'-reader')
    if phase=='extract':
        module.reader=driver
        module.run(work)
    else:
        module.driver=driver
        if phase=='swipe':
            assert module.http is driver.saved.http
            module.run(work,*extra)
        elif phase=='sound':
            module.check(work,*extra)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    audit(sys.argv[1],Path(sys.argv[2]).resolve(strict=True),
          [Path(p).resolve(strict=True) for p in sys.argv[3:]])
