"""Recreate the accepted 24 reader commits without rebuilding either superseded site."""
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
from part17_reader_zip import ROOT,digest,read,write

link=import_module('reader-eight-20261229-link')
delta=link.change
driver=delta.driver
git,h,trial,prev,p=driver.git,driver.h,driver.trial,driver.prev,driver.p
SELF=Path(__file__).resolve()


def replay(view,record):
    """Use a disposable bare sender with the previous reader and access to the author objects."""
    assert view.resolve(strict=True).name=='view.git' and not view.resolve().is_relative_to(ROOT)
    assert git(view,'rev-parse','--is-bare-repository').strip()==b'true' and not git(view,'remote')
    assert not (view/'index').exists() or not git(view,'ls-files')
    first,fix,last=[record[k] for k in ('update','correction','link')]
    assert first['program']==digest(delta.SELF) and first['start']==delta.START
    assert fix['program']==digest(link.previous.SELF) and last['program']==digest(link.SELF)
    assert fix['parent']==first['candidate'] and last['parent']==fix['reader']
    assert first['private']==driver.PIN and fix['author']==link.previous.PIN and last['author']==link.PIN
    blocked,_=h.verify.verify()
    person=prev.source.contact()
    deny=prev.source.needles(person)
    author,reader=driver.earlier.PIN,delta.START
    assert trial.summary(p.repo.reachable(view,reader))==driver.prior['reachable']
    count=0
    for row,expected in ((first,first['pairs']),(fix,[[fix['author'],fix['reader']]]),(last,last['pairs'])):
        changes=h.his.transitions(git(ROOT,*h.his.RAW[:-1],author+'..'+expected[-1][0]))
        with TemporaryDirectory(dir=view.parent) as folder:
            temp=Path(folder)
            paths,scan=trial.delta(temp,changes,{},blocked)
            if row is first:
                assert delta.inputs.check_hits(temp,paths,changes)==first['reviewed'] and scan==first['scan']
            else:
                assert not read(temp/'delta-fields.json') and scan==row['scanned']
            ids={key:trial.identify('blob',path.read_bytes()) for key,path in paths.items()}
            changed={ids[key]:path for key,path in paths.items() if ids[key]!=key}
            if changed:
                assert row is first and len(changed)==10
                trial.store_files(view,'blob',changed)
        for (rev,rows),(left,right) in zip(changes,expected,strict=True):
            assert rev==left
            raw=git(ROOT,'cat-file','commit',rev)
            assert raw.splitlines()[1]==b'parent '+author.encode()
            entries=[]
            for name,_,_,mode,oid in rows:
                assert mode=='100644' and oid!=trial.ZERO
                entries.append((mode+' '+ids[oid]+'\t'+name+'\0').encode())
            git(view,'read-tree',reader)
            git(view,'update-index','-z','--index-info',data=b''.join(entries))
            tree=git(view,'write-tree').decode().strip()
            body=prev.last.mask.render(raw,person,reader,deny,tree)
            assert body.split(b'\n\n',1)[1]==raw.split(b'\n\n',1)[1]
            assert trial.identify('commit',body)==right
            assert git(view,'hash-object','-w','-t','commit','--stdin',data=body).decode().strip()==right
            author,reader=rev,right
            count+=1
        git(view,'read-tree','--empty')
        assert tree==row['tree']
    live=p.repo.reachable(view,reader)
    assert count==24 and author==link.PIN and reader==last['reader']
    assert len(live)==last['objects'] and not live & blocked and trial.summary(live)==last['reachable']
    return dict(author=author,reader=reader,commits=count,tree=tree,reachable=last['reachable'],program=digest(SELF))


def verify(work):
    data={k:read(work/(k+'.json')) for k in ('update','correction','link')}
    with TemporaryDirectory(dir=work) as name:
        view=Path(name)/'view.git'
        view.mkdir()
        git(view,'init','--quiet','--bare','--initial-branch=edition')
        alt=view/'objects/info/alternates'
        with alt.open('xb') as f:
            f.write(((work/'view.git/objects').resolve(strict=True).as_posix()+'\n').encode())
        report=replay(view,data)
        assert not git(view,'for-each-ref')
    assert not view.exists()
    write(work/'replay.json',report)
    print(report,flush=True)


if __name__=='__main__':
    if not __debug__: raise ValueError('Enable assertions')
    verify(driver.directory(sys.argv[1]))
