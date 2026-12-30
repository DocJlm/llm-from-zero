"""Recompute the full sequence of new reader trees and commit IDs in an isolated, unreferenced view."""
from importlib import import_module
from hashlib import sha256
from tempfile import TemporaryDirectory
from pathlib import Path
import json
import sys
from part17_reader_zip import ROOT,digest,read,write

SELF=Path(__file__).resolve()
delta=import_module('reader-seventeen-20261230-delta')
driver,git,h,p,trial,prev=delta.driver,delta.git,delta.h,delta.p,delta.trial,delta.prev


def replay(view,record):
    update=record['update']
    assert update['program']==digest(delta.SELF) and update['private']==delta.PIN
    assert view.resolve(strict=True).name=='view.git' and not view.resolve().is_relative_to(ROOT)
    assert git(view,'rev-parse','--is-bare-repository').strip()==b'true'
    assert not git(view,'remote') and not git(view,'ls-files')
    author,reader=delta.BASE,delta.START
    assert trial.summary(p.repo.reachable(view,reader))==delta.OLD['reachable']
    items=h.his.transitions(git(ROOT,*h.his.RAW[:-1],author+'..'+delta.PIN))
    assert len(items)==len(update['pairs'])==243
    blocked,_=h.verify.verify()
    person=prev.source.contact()
    deny=prev.source.needles(person)
    with TemporaryDirectory(dir=view.parent,prefix='recheck-') as folder:
        tmp=Path(folder)
        paths,stats=trial.delta(tmp,items,{},blocked)
        assert stats==update['scan']
        assert delta.inputs.review_hits(read(tmp/'delta-fields.json'))==update['reviewed']['fields']
        listing,=[oid for _,chunk in items for name,_,_,_,oid in chunk if name==p.MANIFEST]
        old=json.loads(git(view,'show',reader+':'+p.MANIFEST))
        path='labs/reinforcement-experiments/reinforcement-experiments.zip'
        current,=[v for v in read(paths[listing])['release'] if v['path']==path]
        source,=[v for v in old['release'] if v['path']==path]
        assert current['sha256']==update['downloads'][path]['sha256']
        assert source['sha256']==update['downloads'][path]['previous']
        raw=git(view,'show',reader+':'+p.MANIFEST)
        for k in ('bytes','sha256'):
            assert raw.count(str(source[k]).encode())==1
            raw=raw.replace(str(source[k]).encode(),str(current[k]).encode())
        source.update(current)
        assert json.loads(raw)==old and sha256(raw).hexdigest()==update['table']
        paths[listing].write_bytes(raw)
        ids={k:trial.identify('blob',v.read_bytes()) for k,v in paths.items()}
        special={ids[k]:v for k,v in paths.items() if ids[k]!=k}
        assert len(special)==117
        trial.store_files(view,'blob',special)
    assert not Path(folder).exists()
    git(view,'read-tree',reader)
    deleted=[]
    for (rev,rows),(left,right) in zip(items,update['pairs'],strict=True):
        assert rev==left
        raw=git(ROOT,'cat-file','commit',rev)
        assert raw.splitlines()[1]==b'parent '+author.encode()
        changes=[]
        for name,_,_,mode,oid in rows:
            if mode=='000000':
                assert oid==trial.ZERO
                deleted.append(name)
                changes.append(('0 '+trial.ZERO+'\t'+name+'\0').encode())
            else:
                assert mode=='100644' and (ids[oid]!=oid)==(name in {'HANDOFF.md',p.MANIFEST})
                changes.append((mode+' '+ids[oid]+'\t'+name+'\0').encode())
        git(view,'update-index','-z','--index-info',data=b''.join(changes))
        tree=git(view,'write-tree').decode().strip()
        clean=prev.last.mask.render(raw,person,reader,deny,tree)
        assert clean.split(b'\n\n',1)[1]==raw.split(b'\n\n',1)[1]
        assert trial.identify('commit',clean)==right
        assert git(view,'hash-object','-w','-t','commit','--stdin',data=clean).decode().strip()==right
        author,reader=rev,right
    git(view,'read-tree','--empty')
    assert deleted==read(delta.inputs.SELF.with_suffix('.json'))['delta']['deleted']
    assert (author,reader,tree)==(delta.PIN,update['candidate'],update['tree'])
    live=p.repo.reachable(view,reader)
    assert len(live)==update['objects']==140215 and not blocked&live
    assert trial.summary(live)==update['reachable']
    return dict(author=author,reader=reader,commits=len(items),tree=tree,reachable=update['reachable'],program=digest(SELF))


def run(work):
    view=work/'view.git'
    head=git(view,'rev-parse','HEAD')
    assert head.strip().decode()==delta.START
    result=replay(view,dict(update=read(work/'update.json')))
    assert head==git(view,'rev-parse','HEAD') and not git(view,'remote')
    assert not (work/'replay.json').exists()
    write(work/'replay.json',result)
    print('reconstructed',result['reader'],result['commits'])


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    h.b.repo.last.shell()
    run(driver.directory(sys.argv[1]))
