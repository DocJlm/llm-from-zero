"""Trace the remaining direct lab digest links and reproduce the Lab111 reader on both trees."""
from collections import Counter,defaultdict
from hashlib import sha256
from importlib import import_module
import json
from pathlib import Path,PurePosixPath
import subprocess
import sys
from tempfile import TemporaryDirectory

from part17_reader_zip import ROOT,HERE,digest,read,write

audit=import_module('source-trial-review-20261214')
get_bytes=import_module('lab94-output-links-20261214').get_bytes
COURSE='docs/zh-cn/course/16-multimodal/flow-matching.md'
BASE='labs/111-flow-matching/'
READER=BASE+'a_read_evidence.py'
INDEX=BASE+'a-evidence-index-v1.json'
SOLVERS=BASE+'results/a-solvers-sd3-v1.json'
ENTRY='853b4d974d65a5cd2aca263193261c36b3dd2bdea0108992fc4beeffeda779ba'
PIN='7c14d6d89f9226fca64f38ea4709da5888bd0315'


def pointers(obj,value,prefix=()):
    if isinstance(obj,list):
        for i,entry in enumerate(obj):
            yield from pointers(entry,value,(*prefix,str(i)))
    if isinstance(obj,dict):
        for k,entry in obj.items():
            if entry==value:
                yield '/'.join((*prefix,k)),obj
            else:
                yield from pointers(entry,value,(*prefix,k))


def bind_index(index,original,altered,mask):
    # This index verifies the file a reader opens now. Do not rewrite the historical follow-up.
    rows=json.loads(index)['groups']
    group,=[v for v in rows if v['id']=='solvers']
    assert BASE+group['report']==SOLVERS and len(original)==len(altered)==group['bytes']
    assert audit.trial.prior.compare(original,altered,mask,{})>0
    old=sha256(original).hexdigest()
    new=sha256(altered).hexdigest()
    assert group['sha256']==old and index.count(old.encode())==1 and old!=new
    revised=index.replace(old.encode(),new.encode())
    group['sha256']=new
    assert json.loads(revised)['groups']==rows
    return revised


def exercise(dest,before,after,mask):
    assert before[INDEX]==after[INDEX] and before[READER]==after[READER]
    assert sha256(before[READER]).hexdigest()==ENTRY
    raw=(ROOT/COURSE).read_text(encoding='utf8')
    calls=[s.split()[3:] for s in raw.splitlines() if s.startswith('python -X utf8 '+READER)]
    assert calls==[[READER],[READER,'--group','solvers','--failures-only'],
                   [READER,'--group','likelihood-fp32','--case','1']]
    fixed=bind_index(before[INDEX],before[SOLVERS],after[SOLVERS],mask)
    outcomes={}
    with TemporaryDirectory(dir=dest) as tmp:
        work=Path(tmp)
        def run(key,files,ok):
            assert not (work/key).exists()
            current=work/key
            for name,body in files.items():
                target=current/name
                target.parent.mkdir(parents=True,exist_ok=True)
                target.write_bytes(body)
            replies=[]
            for args in calls:
                p=subprocess.run([sys.executable,'-I','-B','-S','-X','utf8',*args],cwd=current,
                                 capture_output=True,timeout=15)
                assert p.returncode==(0 if ok else 2)
                if ok:
                    report=json.loads(p.stdout)
                    assert report['verified_report_files']==12
                    assert all(report[k]==0 for k in ('new_checks_run','models_run','files_written'))
                    replies.append(report)
                else:
                    assert '报告身份不匹配：solvers' in p.stderr.decode('utf8') and not p.stdout
            assert {p.relative_to(current).as_posix():p.read_bytes() for p in current.rglob('*') if p.is_file()}==files
            outcomes[key]=dict(exit_code=0 if ok else 2,calls=len(calls))
            return replies
        baseline=run('original',before,True)
        run('copy_with_original_index',after,False)
        updated={**after,INDEX:fixed}
        replayed=run('copy_with_own_index',updated,True)
        altered=bytearray(updated[SOLVERS])
        altered[1]^=1
        run('one_byte_changed',{**updated,SOLVERS:altered},False)
        assert json.loads(audit.trial.prior.replace_home(json.dumps(baseline).encode(),mask)[0])==replayed
        groups,fail,follow=replayed
        assert (len(groups['groups']),sum(g['cases'] for g in groups['groups']),
                sum(g['recorded_passed'] for g in groups['groups']))==(12,110,109)
        record,=fail['saved_failed_cases']
        assert record['case_number']==11 and record['saved_case']['passed'] is False
        assert record['saved_case']['message']=='expected scalar type Double but found Float'
        case=follow['saved_case']
        assert case['passed'] and case['previous_failure_preserved'] and case['old_passed_cases_rerun']==0
        assert case['previous_report']['sha256']==sha256(before[SOLVERS]).hexdigest()
    # Keep the revised index in the private trial directory only.
    target=dest/'lab111-reader-index-20261215.json'
    if target.exists():
        assert target.read_bytes()==fixed
    else:
        with target.open('xb') as f:
            f.write(fixed)
    return dict(reader=ENTRY,lesson=digest(ROOT/COURSE),original_index=sha256(before[INDEX]).hexdigest(),
                revised_index=digest(target),cases=110,saved_failure=11,executions=outcomes)


def verify(dest):
    prior=read(HERE/'source-trial-review-20261214.json')
    bound=prior['projection']
    assert bound==read(dest/'bound.json') and not dest.is_relative_to(ROOT)
    assert digest(dest/'private-ledger.json')==prior['private_ledger_digest']
    ledger=read(dest/'private-ledger.json')
    inventory,hashes=audit.trial.load(dest.parent)
    paths=defaultdict(list)
    for name,obj in inventory['active'].items():
        paths[obj].append(name)
    links=set()
    for line in (dest.parent/'impacted.jsonl').read_bytes().splitlines():
        producer,ref=json.loads(line)
        for name in paths[ref]:
            if name.startswith('labs/') and not name.startswith('labs/94-'):
                source,=paths[producer]
                links.add((source,name))
    assert len(links)==21
    files={n for link in links for n in link}
    wanted={INDEX,READER}|{BASE+x['report'] for x in read(ROOT/INDEX)['groups']}
    files.update(wanted)
    store=audit.stage(dest,bound)
    def get(rev):
        raw=store.git('ls-tree','-rz',rev,'--',*sorted(files))
        mapping={}
        for row in raw.rstrip(b'\0').split(b'\0'):
            meta,path=row.split(b'\t',1)
            mapping[path.decode()]=meta.decode().split()[2]
        assert mapping.keys()==files
        return mapping
    first=get(bound['revision'])
    second=get(bound['tree'])
    assert first==get(PIN)
    assert all(inventory['active'][name]==h for name,h in first.items())
    content=get_bytes(store,list(set(first.values())|set(second.values())))
    mask=audit.trial.prior.masks(Path(audit.source.profile()))
    for name in files:
        left,right=content[first[name]],content[second[name]]
        assert left==(ROOT/name).read_bytes() and hashes[first[name]]==sha256(left).hexdigest()
        if name in ledger:
            entry=ledger[name]
            assert entry['original_sha256']==hashes[first[name]]
            assert entry['candidate_sha256']==sha256(right).hexdigest()
            assert audit.trial.prior.compare(left,right,mask,{})>0
        else:
            assert left==right
    checked=[]
    for name,report in sorted(links):
        assert name in ledger
        old=hashes[first[name]]
        original=list(pointers(json.loads(content[first[report]]),old))
        projected=list(pointers(json.loads(content[second[report]]),old))
        assert original and [p for p,_ in original]==[p for p,_ in projected]
        fields=[]
        for location,group in projected:
            if location=='results_sha256':
                assert '138-prefix-requests' in report and PurePosixPath(report).with_name('results.json').as_posix()==name
                assert "results_sha256" in (ROOT/'labs/138-prefix-requests/check-model.py').read_text('utf8')
            else:
                assert location.endswith('/sha256') and group['bytes']==len(content[first[name]])
                p=group.get('path') or group['report']
                assert name in (p,(PurePosixPath(report).parent/p).as_posix()),(report,name)
            fields.append(location)
        checked.append(dict(report=report,original_file=name,fields=fields))
    assert sum(len(item['fields']) for item in checked)==26
    def subset(tree):
        return {n:content[tree[n]] for n in wanted}
    lab=exercise(dest,subset(first),subset(second),mask)
    result=dict(script=digest(Path(__file__)),input=bound['revision'],trial=bound['tree'],unchanged_through=PIN,
                affected=Counter(name.split('/')[1] for _,name in links),pairs=checked,
                pairs_count=len(checked),digest_fields=sum(len(item['fields']) for item in checked),
                original_files=len({a for a,b in links}),records=len({b for a,b in links}),lab111=lab)
    write(Path(__file__).with_suffix('.json'),result)
    print(result['affected'],result['original_files'],result['records'],lab['executions'])


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    verify(Path(sys.argv[1]).resolve(strict=True))
