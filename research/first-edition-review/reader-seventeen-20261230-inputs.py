"""Extend only the temporary reader selection with the three old inputs used by new tests."""
from importlib import import_module
from pathlib import Path
import sys
from part17_reader_zip import read,digest,write

SELF=Path(__file__).resolve()
build=import_module('reader-seventeen-20261230-build')
EXTRA=['labs/106-speech-generation/training-inputs-v1.json','labs/106-speech-generation/training_probe.py',
       'research/first-edition-review/part16-connector-record/llava/report.json']

def run(work):
    repo,review,selection=build.checked(work)
    tip=review['candidate']
    git=build.git
    def paths():
        listed=git(repo,'ls-files','-t','-z').decode().split(chr(0))[:-1]
        return {s[2:] for s in listed if s.startswith('H ')}
    was=paths()
    assert len(was)==selection['files']['selected']==10879 and not was.intersection(EXTRA)
    entries=build.p.step.files(repo,tip)
    assert all(p in entries for p in EXTRA)
    build.prev.verify(repo,tip)
    assert not git(repo,'remote')
    early=work/'tests.log'
    if early.exists():
        failed=early.read_text('utf8','replace').splitlines()
        assert sum(s.startswith('not ok ') for s in failed)==2 and '# pass 1199' in failed
        first=dict(exit=1,passed=1199,failed=2,log=digest(early))
    else:first=None
    git(repo,'sparse-checkout','add','--stdin',data=''.join('/'+p+'\n' for p in EXTRA).encode())
    final=paths()
    assert final==was.union(EXTRA)
    for name in EXTRA:
        f=repo/name
        assert f.resolve(strict=True)==f and f.stat().st_nlink==1
        assert f.read_bytes()==git(repo,'show',tip+':'+name)
    build.prev.verify(repo,tip)
    attachment=dict(program=digest(SELF),tip=tip,initial=first,selected=len(final),
                    bytes=sum((repo/p).stat().st_size for p in EXTRA),
                    inputs={p:digest(repo/p) for p in EXTRA})
    write(work/'additional.json',attachment)
    print(attachment['selected'],attachment['bytes'],flush=True)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    build.h.b.repo.last.shell()
    run(build.driver.directory(sys.argv[1]))
