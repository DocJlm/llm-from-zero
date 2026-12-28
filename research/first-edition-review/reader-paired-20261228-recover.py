"""Replay the ninth new commit without retaining another full pack or copying the private recipe."""
from tempfile import TemporaryDirectory
from hashlib import sha256
import json
from importlib import import_module
from pathlib import Path
import sys
from part17_reader_zip import ROOT,HERE,read,write,digest

SELF=Path(__file__).resolve()
history=import_module('reader-paired-20261228-history')
project,proof,receiver=history.pr,history.proof,history.receiver
p,b,his,trial,git,prev=history.p,history.b,history.his,history.trial,history.git,history.prev
PIN,BASE,START=history.PIN,history.BASE,history.START

recipe=history.recipe
AUTHOR='f3ba7dcad301c1b6ca141c54b4dfb6212efb66f0'
READER='b4374ed94e329e376bebd16e99775b6aa443d446'
ORIGINAL='reader-voice-20261228-recovery.json'


def prepare(config):
    assert digest(config)==read(HERE/ORIGINAL)['recipe'] and not config.is_relative_to(ROOT)
    details=read(config)
    assert details['source']==BASE and details['tip']==START
    changes=his.transitions(git(ROOT,*his.RAW[:-1],BASE+'..'+AUTHOR))
    assert len(changes)==9 and changes[-1][0]==AUTHOR
    masks=p.tools.masks(Path(his.source.profile()))
    edited=matches=0
    for i,(rev,rows) in enumerate(changes,details['commits']):
        for j,(name,mode,old,current,oid) in enumerate(rows):
            assert current=='100644'
            if name!='HANDOFF.md':
                continue
            raw=git(ROOT,'cat-file','blob',oid)
            data,count=p.tools.replace_home(raw,masks)
            assert count==p.tools.compare(raw,data,masks,{}) and count>0
            target=trial.identify('blob',data)
            assert target not in details['instructions']
            details['instructions'][target]=[oid,'mask']
            details['edits'].setdefault(str(i),{})[str(j)]=target
            matches+=count
            edited+=1
    assert edited==3 and matches==114
    details['kinds']['mask']+=edited
    return details


def measure(config,reader):
    details=prepare(config)
    assert git(reader,'rev-parse','HEAD').decode().strip()==READER
    private=p.repo.reachable(ROOT,AUTHOR)
    current=p.repo.reachable(reader,READER)
    assert not current & history.verify.verify()[0]
    return dict(source=AUTHOR,tip=READER,commits=1962,objects=len(current),reachable=trial.summary(current),
                inputObjects=len(private),shared=len(current&private))


def check(config,expected):
    assert not config.is_relative_to(ROOT) and expected['source']==AUTHOR and expected['tip']==READER
    details=prepare(config)
    details.update(expected)
    # Supply this revision for the duration of the historical converter only.
    source=recipe.SOURCE
    assert source==BASE
    try:
        recipe.SOURCE=AUTHOR
        with TemporaryDirectory(dir=config.parent,prefix='index-replay-') as temp:
            result=recipe.replay(details,Path(temp).resolve()/'view.git')
        assert not Path(temp).exists()
    finally:
        recipe.SOURCE=source
    assert result['commits']==1962 and result['reachable']==expected['reachable']
    return dict(result,privateInput=digest(config),inputLength=config.stat().st_size,
                converter=digest(recipe.SELF),driver=digest(SELF),expected=expected,released=True)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('enable assertions')
    b.repo.last.shell()
    config=Path(sys.argv[1]).resolve(strict=True)
    if len(sys.argv)>2:
        work=Path(sys.argv[2]).resolve(strict=True)
        assert work.parent==config.parent and work.name.startswith('paired-reader-')
        expected=measure(config,work/'reader')
        assert expected['reachable']==read(work/'changed/next.json')['reachable']
        result=check(config,expected)
        write(work/'changed/recovery.json',result)
    else:
        baseline=read(HERE/'reader-paired-20261228-recovery.json')
        result=check(config,baseline['expected'])
        assert result==baseline
    print(result['tip'],result['commits'],result['objects'],result['shared'],result['bytes'])
