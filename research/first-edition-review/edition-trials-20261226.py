"""Extend the existing local masked branch in an independent directory, then test its bundle."""
from importlib import import_module
from pathlib import Path
from tempfile import mkdtemp
import os
import sys
from zipfile import ZipFile
from io import BytesIO

from part17_reader_zip import HERE,ROOT,read,write,digest

SELF=Path(__file__).resolve()
mask=import_module('edition-private-email-20261226-trial')
step=mask.step
src=mask.source
trial=mask.trial
git=mask.git
review=read(HERE/'edition-private-email-20261226-trial.json')
BASE=review['tip']
RAW=review['source']
LAST='a6b3d4942f32d76289c465e3b0b03365768e52a0'
SITE='2d6b17ef10f5783c6c400e3fa0d1dcb19a627c03'
REF='refs/heads/edition'
ZIP='docs/public/labs/repeat-trials/repeat-trials.zip'


def shell():
    for key in ('GIT_DIR','GIT_WORK_TREE','GIT_OBJECT_DIRECTORY','GIT_ALTERNATE_OBJECT_DIRECTORIES','GIT_COMMON_DIR'):
        assert key not in os.environ
    os.environ.update(GIT_OPTIONAL_LOCKS='0',GIT_NO_REPLACE_OBJECTS='1',GIT_NO_LAZY_FETCH='1',GIT_ALLOW_PROTOCOL='file')


def borrow(work,name,prior):
    repo=work/name
    assert not repo.exists() and not prior.is_symlink() and not prior.is_relative_to(ROOT)
    git(work,'init','-q','--bare','--initial-branch=edition',name)
    assert not git(repo,'for-each-ref') and not git(repo,'remote')
    return repo


def attach(repo,prior):
    objects=prior/'objects'
    assert objects.resolve(strict=True)==objects and objects!=ROOT/'.git/objects'
    with (repo/'objects/info/alternates').open('xb') as f:
        f.write((objects.as_posix()+'\n').encode())
    assert git(repo,'cat-file','-t',BASE)==b'commit\n'
    git(repo,'update-ref',REF,BASE,trial.ZERO)


def run(prior,where):
    assert where.resolve(strict=True)==where and where.parent==prior.parent
    assert review['program']==digest(Path(mask.__file__)) and review['coverage']['check']==digest(Path(src.__file__))
    assert git(prior,'rev-parse',REF)==(BASE+'\n').encode() and not git(prior,'remote')
    assert RAW==src.SOURCE
    email=src.contact()
    needles=src.needles(email)
    broken=step.history.variants(step.history.scan.local_paths(step.history.source.profile()))
    prior_chain=src.validate(prior,BASE,src.MASK)
    assert len(prior_chain)==1762
    chain=src.validate(ROOT,LAST,email)
    assert chain[len(prior_chain)-1]==RAW and chain[-1]==LAST
    delta=step.history.transitions(git(ROOT,*step.history.RAW[:-1],RAW+'..'+LAST))
    assert [rev for rev,_ in delta]==chain[len(prior_chain):]
    assert not git(ROOT,'diff','--name-only',SITE,LAST,'--','docs','labs','scripts','tests','publishing','.github')
    files,stats=trial.delta(where,delta,{},set())
    assert stats['field_files']==0
    ids={h:trial.identify('blob',p.read_bytes()) for h,p in files.items()}
    auxiliaries=0
    archive=read(HERE/'repeat-trials-20261226-package.json')
    for oid,path in files.items():
        data=path.read_bytes()
        assert not src.matched(data,needles) and not step.history.matches(data,broken)
        if data.startswith(b'PK\x03\x04'):
            assert digest(path)==archive['sha256'] and archive['path']==ZIP
            with ZipFile(BytesIO(data)) as z:
                assert sorted(archive['members'])==z.namelist() and z.testzip() is None
                for name in z.namelist():
                    raw=z.read(name)
                    assert not src.matched(raw,needles) and not step.history.matches(raw,broken)
                    auxiliaries+=1
    assert auxiliaries==6
    repo=borrow(where,'writer.git',prior)
    attach(repo,prior)
    trial.store_files(repo,'blob',{ids[k]:p for k,p in files.items()})
    git(repo,'read-tree',BASE)
    original=RAW
    prev=BASE
    active=step.files(prior,BASE)
    assert len(active)==review['files']
    mapping=[]
    touched=set()
    messages={}
    for rev,changes in delta:
        payload=[]
        for name,oldmode,old,mode,new in changes:
            assert name.split('/')[0] in {'docs','research','HANDOFF.md','tests','labs'}
            assert mode=='100644' and new!=trial.ZERO
            assert not src.matched(name.encode(),needles) and not step.history.matches(name.encode(),broken)
            if old==trial.ZERO:
                assert oldmode=='000000' and name not in active
            else:
                expected=ids.get(old,old)
                if name=='HANDOFF.md' and old not in ids:
                    handler=trial.tree_trial.trial.prior
                    masked,count=handler.replace_home(git(ROOT,'cat-file','blob',old),handler.masks(Path(step.history.source.profile())))
                    assert count>0
                    expected=trial.identify('blob',masked)
                assert active[name]==(oldmode,expected),name
            if name!='HANDOFF.md':
                assert new==ids[new],name
            active[name]=(mode,ids[new])
            touched.add(name)
            payload.append((mode+' '+ids[new]+'\t'+name+'\0').encode())
        git(repo,'update-index','-z','--index-info',data=b''.join(payload))
        root=git(repo,'write-tree').decode().strip()
        raw=git(ROOT,'cat-file','commit',rev)
        assert raw.splitlines()[1]==b'parent '+original.encode()
        changed=mask.render(raw,email,prev,needles,root)
        assert not step.history.matches(changed,broken) and changed.split(b'\n\n',1)[1]==raw.split(b'\n\n',1)[1]
        oid=git(repo,'hash-object','-t','commit','-w','--stdin',data=changed).decode().strip()
        assert oid==trial.identify('commit',changed)
        mapping.append([rev,oid])
        messages[oid]=changed
        original,prev=rev,oid
    git(repo,'update-ref',REF,prev,BASE)
    assert active==step.files(repo,prev)
    assert ZIP in touched
    assert all(name.startswith('labs/203-repeat-trials/') for name in touched if name.startswith('labs/'))
    bundle=where/'update.bundle'
    git(repo,'-c','pack.threads=2','bundle','create',str(bundle),BASE+'..'+REF)
    receiver=borrow(where,'reader.git',prior)
    try:
        git(receiver,'bundle','verify',str(bundle))
    except RuntimeError as failure:
        assert failure.args[0][0]=='bundle' and failure.args[0][1]!=0
    else:
        raise AssertionError('Missing base unexpectedly accepted')
    attach(receiver,prior)
    git(receiver,'bundle','verify',str(bundle))
    assert git(receiver,'bundle','unbundle',str(bundle)).decode().splitlines()==[prev+' '+REF]
    git(receiver,'update-ref',REF,prev,BASE)
    assert step.files(receiver,prev)==active and not git(receiver,'remote')
    assert git(receiver,'for-each-ref','--format=%(objectname) %(refname)').decode().splitlines()==[prev+' '+REF]
    checked=src.validate(receiver,prev,src.MASK)
    assert checked==prior_chain+[r[1] for r in mapping] and not set(checked)&set(chain)
    assert all(buf==messages[h] and kind=='commit' for h,kind,buf in trial.raw_items(receiver,list(messages)))
    received={h:files[raw] for raw,h in ids.items()}
    for h,kind,buf in trial.raw_items(receiver,sorted(received)):
        assert kind=='blob' and received[h].read_bytes()==buf
    assert all(active[name]==('100644',git(ROOT,'rev-parse',LAST+':'+name).decode().strip())
               for name in touched if name.startswith(('labs/','docs/','tests/')))
    assert git(prior,'rev-parse',REF)==(BASE+'\n').encode()
    report=dict(source=LAST,baseline=RAW,prior=BASE,tip=prev,paired=mapping,history=len(checked),
                program=digest(SELF),earlier=digest(HERE/'edition-private-email-20261226-trial.json'),
                candidate_files=len(active),paths=len(touched),inspected=stats,
                site_input=SITE,archive_members=auxiliaries,bundle=digest(bundle),bytes=bundle.stat().st_size,
                refused_without_base=True,alternate_objects=True,standalone=False,uploaded=False)
    write(where/'receipt.json',report)
    write(SELF.with_suffix('.json'),report)
    print(prev,len(checked),stats,len(touched),bundle.stat().st_size,flush=True)


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=2:
        raise SystemExit('Supply local identity directory and enable assertions')
    shell()
    folder=Path(sys.argv[1]).resolve(strict=True)
    assert folder.name.startswith('identity-') and not folder.is_relative_to(ROOT)
    where=Path(mkdtemp(dir=folder,prefix='trials-'))
    print(where.name,flush=True)
    run(folder/'review.git',where)
