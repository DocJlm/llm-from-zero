"""Build and independently test an offline reader index without publishing the private history tables."""
from collections import Counter
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import subprocess
import sys

from part17_reader_zip import ROOT, HERE, read, digest, write

SELF=Path(__file__).resolve()
READER=ROOT/'research/verify-records'
INDEX=READER/'versions.json'
PIN=HERE/'history-projection-20261226.json'
CURRENT='7302f4f824d224b6926fcb647519803f16381ed2'
links=import_module('history-projection-20261226-links')
trial=links.trial


def index_inputs(work):
    record=read(PIN)
    for name,h in record['tools'].items():
        assert digest(HERE/name)==h
    private=work/'reader-versions.json'
    assert digest(private)==record['links']['version_table']
    version=read(private)
    assert version['source']==record['source']==trial.PIN
    assert version['tip']==record['graph']['tip']==trial.git(work/'candidate.git','rev-parse',trial.REF).decode().strip()
    items={n:(h,r['copy']) for h,r in version['items'].items() for n in r['files']}
    assert len(items)==sum(len(r['files']) for r in version['items'].values())==1341
    delta=trial.git(ROOT,'diff','--name-only','-z',trial.PIN,CURRENT).decode().split('\0')[:-1]
    assert set(delta)&items.keys()=={'HANDOFF.md'}
    items.pop('HANDOFF.md')
    assert sum(b is None for a,b in items.values())==8
    return version,items


def build(version,items):
    keys=set()
    for name,(a,b) in items.items():
        assert name.isascii() and a!=b
        keys.add(sha256(b'\0'.join([name.encode(),a.encode(),(b or 'omitted').encode()])).hexdigest())
    assert len(keys)==len(items)
    body=dict(source=version['source'],candidate=version['tip'],entries=sorted(keys))
    data=(json.dumps(body,indent=2)+'\n').encode('ascii')
    if not INDEX.exists():
        INDEX.parent.mkdir(exist_ok=True)
        with INDEX.open('xb') as out:
            out.write(data)
    assert INDEX.read_bytes()==data
    print(len(keys),digest(INDEX),flush=True)


def compare_bytes(work,items,reader):
    index=reader.load_index()
    isolated=work/'reader'
    stats=Counter()
    for name,(primary,revision) in sorted(items.items()):
        before=reader.check_file(index,ROOT,name,primary)
        assert before==dict(path=name,original=primary,actual=primary,status='original')
        stats['original']+=1
        result=reader.check_file(index,isolated,name,primary)
        label='revised' if revision else 'omitted'
        assert result==dict(path=name,original=primary,actual=revision,status=label)
        stats[label]+=1
        changed=('1' if primary[0]=='0' else '0')+primary[1:]
        wrong='mismatch' if revision else 'missing'
        assert reader.identify(index,'other/'+name,primary,revision)==wrong
        assert reader.identify(index,name,changed,revision)==wrong
        stats['other_path']+=1
        stats['other_primary']+=1
        if revision:
            different=('1' if revision[0]=='0' else '0')+revision[1:]
            assert reader.identify(index,name,primary,different)=='mismatch'
            stats['other_revision']+=1
            stats['copy_bytes']+=(isolated/name).stat().st_size
        else:
            assert not (isolated/name).exists()
    return dict(stats)


def isolated_check(work,reader):
    import shutil
    results=[]
    with TemporaryDirectory(dir=work) as temp:
        root=Path(temp)
        inspector=root/'research/verify-records'
        inspector.mkdir(parents=True)
        check=inspector/'check.py'
        catalog=inspector/'versions.json'
        shutil.copyfile(READER/'check.py',check)
        shutil.copyfile(INDEX,catalog)

        def call(name,code,*args,expected=None):
            action=[sys.executable,'-IB','-X','utf8','-O',str(check),*args,'--json']
            run=subprocess.run(action,cwd=root,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=90)
            assert run.returncode==code,(name,run.returncode,run.stderr[-300:])
            if expected is None:
                assert run.stderr and not run.stdout
            else:
                assert not run.stderr and json.loads(run.stdout)['status']==expected
            results.append(dict(case=name,code=code,status=expected or 'error'))
            return json.loads(run.stdout) if run.stdout else None

        for lab,(folder,archive,manifest,record,pin) in reader.LABS.items():
            public='docs/public/labs/'+folder
            dest=root/public
            shutil.copytree(work/'reader'/public,dest)
            target=root/record
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(work/'reader'/record,target)
            auth=call(lab+' exact',3,'lab',lab,expected='revised')
            assert call(lab+' allow',0,'lab',lab,'--accept-revision',expected='revised')==auth
            assert auth==reader.check_lab(reader.load_index(),work/'reader',lab)
            assert auth['commands']==10 and auth['members']==(121 if lab=='144' else 62)
            assert auth['downloads']==(127 if lab=='144' else 68)
            generic=['file',record,auth['original']]
            call(lab+' one',3,*generic,expected='revised')
            call(lab+' win',0,'file',record.replace('/','\\'),auth['original'].upper(),
                 '--accept-revision',expected='revised')
            wrong=root/('wrong-'+lab+'.json')
            shutil.copyfile(target,wrong)
            call(lab+' wrong path',1,'file',wrong.name,auth['original'],'--accept-revision',expected='mismatch')
            original_copy=target.read_bytes()
            target.write_bytes(original_copy+b' ')
            call(lab+' extra whitespace',1,'lab',lab,'--accept-revision',expected='mismatch')
            target.unlink()
            call(lab+' missing',2,'lab',lab,'--accept-revision',expected='missing')
            target.write_bytes(original_copy)
            for file in ['execution-summary-v1.json',archive,'SHA256SUMS.txt']:
                path=dest/file
                body=path.read_bytes()
                path.write_bytes(body+b' ')
                call(lab+' altered '+file,2,'lab',lab,'--accept-revision')
                path.write_bytes(body)
        assert call('one original',0,'file',record,auth['actual'],expected='original')['actual']==auth['actual']
        call('short',2,'file',record,auth['original'][:8])
        call('nonhex',2,'file',record,'x'*64)
        call('relative',2,'file','../anything',auth['original'])
        call('absolute',2,'file',str(target),auth['original'])
        call('other missing file',2,'file','none',auth['original'],expected='missing')
        table=read(work/'reader-versions.json')['items']
        omitted=next(h for h,item in table.items() if item['copy'] is None)
        missing=table[omitted]['files'][0]
        call('omitted',4,'file',missing,omitted,'--accept-revision',expected='omitted')
        call('wrong omitted',2,'file',missing,auth['original'],'--accept-revision',expected='missing')
        catalog.write_bytes(catalog.read_bytes()+b' ')
        call('modified index',2,'lab','145','--accept-revision')
    return results


def verify(work,version,items):
    from importlib.util import module_from_spec, spec_from_file_location
    spec=spec_from_file_location('check_records',READER/'check.py')
    reader=module_from_spec(spec)
    spec.loader.exec_module(reader)
    totals=compare_bytes(work,items,reader)
    cases=isolated_check(work,reader)
    index=reader.load_index()
    labs=[]
    for number in reader.LABS:
        first=reader.check_lab(index,ROOT,number)
        second=reader.check_lab(index,work/'reader',number)
        assert first['status']=='original' and second['status']=='revised'
        assert first==dict(second,status='original',actual=first['original'])
        labs.append(dict(number=number,downloads=first['downloads'],members=first['members'],
                         commands=first['commands'],raw=first['status'],candidate=second['status']))
    report=dict(program=digest(SELF),reader=digest(READER/'check.py'),entries=digest(INDEX),
                origin=version['source'],tip=version['tip'],baseline=CURRENT,prior=digest(PIN),
                totals=totals,portable=cases,labs=labs,uploaded=False)
    write(SELF.with_suffix('.json'),report)
    print(totals,len(cases),flush=True)


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=3 or sys.argv[1] not in ('build','verify'):
        raise SystemExit('build|verify LOCAL_PROJECTION with assertions enabled')
    work=Path(sys.argv[2]).resolve(strict=True)
    version,items=index_inputs(work)
    build(version,items)
    if sys.argv[1]=='verify':
        verify(work,version,items)
