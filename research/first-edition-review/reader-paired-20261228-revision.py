"""Append only the verified reading-position patch to the standalone receiver.
All generation, transport and browser operations use local disposable directories.
"""
import json
import shutil
from tempfile import TemporaryDirectory
from importlib import import_module
from pathlib import Path
import sys
from part17_reader_zip import ROOT,HERE,read,write,digest

SELF=Path(__file__).resolve()
history=import_module('reader-paired-20261228-history')
project,proof,receiver=history.pr,history.proof,history.receiver
p,b,his,trial,git,prev=history.p,history.b,history.his,history.trial,history.git,history.prev
PIN,BASE,START=history.PIN,history.BASE,history.START

builder=import_module('reader-paired-20261228-build')
old=import_module('reader-voice-20261228-reader')
sources=import_module('reader-voice-20261228-sources')
visual,http=old.visual,old.http

review=import_module('reader-paired-20261228-site')
EXPECTED={'docs/.vitepress/config.mjs','docs/.vitepress/theme/components/ReadingProgress.vue','tests/reading-position.test.mjs'}
py=[sys.executable,'-B','-X','utf8']


def paths(raw):
    b.repo.last.shell()
    work=Path(raw).resolve(strict=True)
    assert work.name.startswith('paired-reader-') and not work.is_relative_to(ROOT)
    logs=work/'changed'
    logs.mkdir(exist_ok=True)
    reader=work/'reader'
    assert not git(reader,'remote') and not (reader/'.git/objects/info/alternates').exists()
    parent=read(work/'all-checked.json')
    assert parent['build']['private']==PIN and parent['build']['projection']['independent']
    assert not parent['uploaded'] and parent['build']['transport']['tests']==28
    author=git(ROOT,'rev-parse','HEAD').decode().strip()
    assert git(ROOT,'rev-parse',author+'^').decode().strip()==PIN
    assert set(git(ROOT,'diff','--name-only',PIN,author).decode().splitlines())==EXPECTED
    return reader,logs,parent,author


def extend(reader,logs,parent,author):
    oldtip=parent['build']['source']
    prev.verify(reader,oldtip)
    blocked,_=history.verify.verify()
    before=p.repo.reachable(reader,oldtip)
    assert trial.summary(before)==parent['build']['projection']['reachable']
    changes=his.transitions(git(ROOT,*his.RAW[:-1],PIN+'..'+author))
    (rev,rows),=changes
    assert rev==author and {r[0] for r in rows}==EXPECTED
    deny=prev.source.needles(prev.source.contact())
    private=his.variants(his.scan.local_paths(his.source.profile()))
    with TemporaryDirectory(dir=logs) as tmp:
        mapped,stats=trial.delta(Path(tmp),changes,{},blocked)
        assert not any(stats.get(k,0) for k in ('field_files','members','mentions','new_handoffs'))
        assert len(mapped)==stats['objects']==3
        for oid,path in mapped.items():
            assert trial.identify('blob',path.read_bytes())==oid and not prev.source.matched(path.read_bytes(),deny)
        trial.store_files(reader,'blob',mapped)
    previous=p.step.files(reader,oldtip)
    target=dict(previous)
    for name,oldmode,oid,mode,new in rows:
        assert oldmode==mode=='100644' and previous[name]==(oldmode,oid)
        assert trial.identify('blob',(reader/name).read_bytes())==oid
        assert new in mapped
        target[name]=(mode,new)
    # A separate index lets Git verify checkout conflicts against the old tip first.
    import os
    env=dict(os.environ,GIT_INDEX_FILE=str(logs/'append.index'))
    def index(*args,data=None):
        return project.voice.git(reader,*args,env=env,data=data)
    index('read-tree',oldtip)
    index('update-index','-z','--index-info',data=b''.join(
        (mode+' '+new+'\t'+name+'\0').encode() for name,_,_,mode,new in rows))
    tree=index('write-tree').decode().strip()
    raw=git(ROOT,'cat-file','commit',author)
    clean=prev.last.mask.render(raw,prev.source.contact(),oldtip,deny,tree)
    assert raw.split(b'\n\n',1)[1]==clean.split(b'\n\n',1)[1] and not his.matches(clean,private)
    newtip=git(reader,'hash-object','-t','commit','-w','--stdin',data=clean).decode().strip()
    assert trial.identify('commit',clean)==newtip and p.step.files(reader,newtip)==target
    assert git(reader,'rev-parse',newtip+'^').decode().strip()==oldtip
    after=p.repo.reachable(reader,newtip)
    assert before<after and trial.inventory(reader).keys()==after and not after & blocked
    for oid,kind,data in trial.raw_items(reader,sorted(after-before)):
        assert trial.identify(kind,data)==oid and not prev.source.matched(data,deny) and not his.matches(data,private)
    assert len(prev.source.validate(reader,newtip,prev.source.MASK))==1962
    git(reader,'read-tree','-m','-u',oldtip,newtip)
    git(reader,'update-ref',p.a.anchor,newtip,oldtip)
    prev.verify(reader,newtip)
    for filename in EXPECTED:
        assert digest(ROOT/filename)==digest(reader/filename)
    receiver.scope.check_objects(reader,blocked,project.blocked['current'])
    write(logs/'next.json',dict(source=newtip,private=author,old=oldtip,tree=tree,commits=1962,scanned=stats,
        files={path:digest(reader/path) for path in sorted(EXPECTED)},removed=len(blocked),
        objects=len(after),reachable=trial.summary(after),added=len(after-before),independent=True))
    print('verified increment',newtip,len(after),flush=True)

def build(reader,logs,parent,author,lint):
    record=read(logs/'next.json')
    tip=record['source']
    assert record['private']==author and record['old']==parent['build']['source']
    assert digest(lint)==b.step.ship.LINTER_SHA and not (logs/'build.json').exists()
    prev.verify(reader,tip)
    tasks={}
    def run(key,cmd,extra=None):
        evidence=logs/(key+'.json')
        log=logs/(key+'.log')
        if not evidence.exists():
            if log.exists():
                failed=logs/(key+'-failed-'+digest(log)[:16]+'.log')
                assert not failed.exists()
                log.rename(failed)
            result=prev.command(reader,logs,key,cmd,extra)
            write(evidence,dict(result,tip=tip))
        done=read(evidence)
        assert done['tip']==tip and done['exit']==0 and done['log']==digest(log)
        tasks[key]=done
    lock=read(reader/'package-lock.json')['packages']
    packages=read(reader/'node_modules/.package-lock.json')['packages']
    assert len(packages)==parent['build']['installed']==249
    for name,package in packages.items():
        for field in ('version','integrity'):
            assert package[field]==lock[name][field]
    run('catalog',['node','scripts/build-catalog.mjs'])
    run('tests',['node','--test','--test-concurrency=2','tests/*.test.mjs'])
    text=(logs/'tests.log').read_text('utf8').splitlines()
    assert all('# '+s in text for s in ('tests 883','pass 883','fail 0','skipped 0','cancelled 0','todo 0'))
    checks=parent['build']['rechecked']+[
        'a fourth-level exercise can supply the label while older paragraph positions keep their ordinals']
    assert all(sum(line.startswith('ok ') and line.endswith(' - '+s) for line in text)==1 for s in checks)
    run('publish-tests',py+['-m','unittest','discover','-s','publishing'])
    text=(logs/'publish-tests.log').read_text('utf8')
    assert 'Ran 28 tests' in text and text.strip().endswith('OK')
    run('samples',[sys.executable,'-I','-B','-X','utf8','-S','scripts/verify-sample-origins.py'])
    run('records-only',py+['research/first-edition-review/voice-distribution-20261228.py'])
    assert read(logs/'records-only.log')['zip']==project.voice.CURRENT==digest(reader/project.voice.ZIP)
    assert git(reader,'rev-parse',tip+':'+project.voice.ZIP).decode().strip()==project.blocked['current']
    run('records',py+['scripts/verify-records.py'])
    text=(logs/'records.log').read_text('utf8')
    assert tip in text and '4205' in text and '读者副本' in text
    prev.verify(reader,tip)
    run('bundle',['node','--max-old-space-size=5760','--max-semi-space-size=8',
                  'scripts/stage-pages.mjs',prev.PREVIEW],
        dict(LLM_BOOK_REVIEW_DIR=str(logs),GOMAXPROCS='3',GOMEMLIMIT='480MiB',RAYON_NUM_THREADS='3'))
    site,=logs.glob('pages-*')
    manifest=read(site/'manifest.json')
    assert manifest['tag']==prev.PREVIEW and not manifest['uploaded'] and len(manifest['release'])==29
    prev.verify(reader,tip)
    key=digest(site/'manifest.json')
    assert key!=parent['build']['manifest']
    if not (logs/'stage.json').exists():
        write(logs/'stage.json',dict(source=tip,private=author,manifest=key,uploaded=False,tests=883))
    package=logs/'package'
    run('prepare',py+['publishing/prepare.py',str(site),'--source',tip,'--out',str(package)])
    prepared=read(package/'receipt.json')
    assert prepared['commit']==tip and prepared['rehearsal'] and not prepared['uploaded']
    assert prepared['site']['pages']==560 and prepared['site']['local']==172 and prepared['site']['remote']==29
    assert prepared['repository']['routes']>=560 and not prepared['repository']['fixed_revisions']
    assert prepared['gzip_sha256']==b.stream_digest(package/prepared['package'])
    assert prepared['manifest_sha256']==key
    run('receive',py+['publishing/check_local.py',str(site),str(package),str(lint)])
    result=read(package/'transport.json')
    assert result['prepared']==prepared and not result['uploaded']
    assert result['read_back']==prepared['tree_deployed'] and result['local_http_responses']==30
    assert result['transferred']==prepared['gzip_bytes']+prepared['trees']['release']['bytes'] and result['tests']==28
    assert prepared['trees']['release']==parent['build']['transport']['prepared']['trees']['release']
    prev.verify(reader,tip)
    write(logs/'build.json',dict(read(logs/'stage.json'),projection=record,actions=tasks,testsChecked=checks,
          transport=result,installed=len(packages),program=digest(SELF)))
    print('prepared',tip,key,flush=True)


if __name__=='__main__':
    reader,logs,parent,author=paths(sys.argv[1])
    if not (logs/'next.json').exists():
        extend(reader,logs,parent,author)
    build(reader,logs,parent,author,Path(sys.argv[2]).resolve(strict=True))
