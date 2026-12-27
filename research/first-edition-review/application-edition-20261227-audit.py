"""Bind the frozen history, path, recording and gesture checks to the new isolated root."""
from importlib import import_module
from pathlib import Path
import sys

from part17_reader_zip import HERE, read, digest

OLD='reader-arrows-20261227'
NAME='application-edition-20261227'
project=import_module(NAME+'-project')


def extract(work,reader,module):
    from hashlib import sha256
    from zipfile import ZipFile
    import os,shutil
    from part17_reader_zip import write
    paths,NAME=module.paths,module.NAME
    site,record,receipt=reader.locate(work)
    prior=read(work/'sizes.json')
    assert prior['source']==record['source'] and prior['program']==digest(Path(paths.__file__))
    assert prior['top']['units'][NAME]==max(prior['top']['units'].values())
    manifest=read(site/'manifest.json')
    moves={r['path']:r['name'] for r in manifest['release']}
    package=site/'release'/moves[NAME] if NAME in moves else site/'pages'/NAME
    value=digest(package)
    assert value+'  '+NAME in (site/'pages/labs/archive-checksums.txt').read_text('utf8').splitlines()
    checks=module.selftest()
    shell=shutil.which('pwsh')
    assert os.name=='nt' and shell
    with ZipFile(package) as z:
        assert all(not i.is_dir() and (i.external_attr>>16)&0o170000!=0o120000 for i in z.infolist())
        entries,_=paths.audit((i.filename,(i.file_size,None)) for i in z.infolist())
        expected={i.filename:sha256(z.read(i)).hexdigest() for i in z.infolist()}
    assert len(expected)==entries['files']==1238 and entries['longest']==prior['deepestPath']
    trials={}
    for name,suffix in [('compact','r'),('nested','家庭学习资料/机器学习 实验项目/资料检索/第四次核对/解压结果')]:
        trials[name]=module.attempt(shell,package,expected,suffix)
        print(name,trials[name],flush=True)
    assert trials['compact']['complete']
    assert trials['compact']['maximum'] < 260 <= trials['nested']['maximum']
    write(work/'long-zip.json',dict(commit=record['source'],manifest=record['manifest'],program=digest(Path(__file__)),base=digest(Path(module.__file__)),
          archive=value,source=NAME,syntheticRejections=checks,entries=entries,trials=trials,released=True))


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
        extract(work,driver,module)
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
