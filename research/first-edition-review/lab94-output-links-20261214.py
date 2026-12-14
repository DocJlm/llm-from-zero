"""Bind each recorded stdout to its three parent records and both copies of the run."""
from collections import Counter
from hashlib import sha256
from importlib import import_module
from io import BytesIO
from pathlib import Path, PurePosixPath
import json
import sys

from part17_reader_zip import HERE, digest, read, write

audit=import_module('source-trial-review-20261214')
BASE='labs/94-task-state/results/'


def get_bytes(store, ids):
    keys=sorted(set(ids))
    response=BytesIO(store.git('cat-file','--batch',raw=('\n'.join(keys)+'\n').encode()))
    data={}
    for key in keys:
        h,kind,n=response.readline().decode().split()
        assert h==key and kind=='blob'
        content=response.read(int(n))
        assert response.read(1)==b'\n' and audit.trial.oid(content)==key
        data[key]=content
    assert not response.read(1)
    return data


def validate(log, data, expected, session):
    assert len(log)==data['stdout_bytes']==expected['bytes']
    assert data['stdout_sha256']==expected['original_sha256']
    assert session==data['session_id']
    assert sha256(log).hexdigest()==expected['candidate_sha256']
    lines=[json.loads(line) for line in log.splitlines()]
    assert lines==data['messages']
    return len(lines)


def review(dest):
    check=HERE/'source-trial-review-20261214.json'
    prior=read(check)
    assert prior['check']==digest(Path(audit.__file__))
    assert digest(dest/'private-ledger.json')==prior['private_ledger_digest']
    ledger={k:v for k,v in read(dest/'private-ledger.json').items() if k.startswith(BASE)}
    assert len(ledger)==622
    bound=read(dest/'bound.json')
    assert bound==prior['projection']
    store=audit.stage(dest,bound)
    def tree(revision):
        return {k.decode():h for k,(_,h) in store.read_tree(revision).items() if k.startswith(BASE.encode())}
    source=tree(bound['revision'])
    revised=tree(bound['tree'])
    assert source.keys()==revised.keys() and {n for n in source if source[n]!=revised[n]}==ledger.keys()
    reports={n for n in source if n.count('/')==4 and n.endswith('/report.json')}
    assert len(reports)==7
    data=get_bytes(store,[table[n] for table in (source,revised) for n in list(ledger)+list(reports)])
    mask=audit.trial.prior.masks(Path(audit.source.profile()))
    edges=set()
    counts=Counter()
    scopes={}
    for name,row in ledger.items():
        a,b=data[source[name]],data[revised[name]]
        assert sha256(a).hexdigest()==row['original_sha256']
        assert sha256(b).hexdigest()==row['candidate_sha256'] and len(b)==row['bytes']
        occurrences=audit.trial.prior.compare(a,b,mask,{})
        assert occurrences>0
        counts['replaced_positions']+=occurrences
    seen=set()
    for name in sorted(reports):
        subset=Counter()
        report=json.loads(data[source[name]])
        assert source[name]==revised[name]
        for row in report['artifacts']:
            path=(PurePosixPath(name).parent/row['path']).as_posix()
            if path not in ledger:
                continue
            assert path not in seen
            seen.add(path)
            assert row['sha256']==ledger[path]['original_sha256'] and row['bytes']==ledger[path]['bytes']
            edges.add((source[path],source[name]))
            subset['report_links']+=1
        scopes[name.split('/')[3]]=subset
    assert seen==ledger.keys()
    negative=Counter()
    seen=set()
    for path,row in ledger.items():
        if not path.endswith('.stdout.bin'):
            continue
        p=PurePosixPath(path)
        root=p.parent.parent
        session=p.name.removesuffix('.stdout.bin')
        direct=(p.parent/(session+'.parent.json')).as_posix()
        parent=(root/'parent.json').as_posix()
        result=(root/'result.json').as_posix()
        seen.update((direct,parent,result,path))
        scope=scopes[p.parts[3]]
        scope['outputs']+=1
        for target in (direct,parent,result):
            edges.add((source[path],source[target]))
        for table in (source,revised):
            meta=json.loads(data[table[direct]])
            group=json.loads(data[table[parent]])['workers']
            assert group==json.loads(data[table[result]])['execution']['workers']
            assert [w for w in group if w['session_id']==session]==[meta]
            log=data[table[path]]
            expected=row if table is revised else dict(row,candidate_sha256=row['original_sha256'])
            messages=validate(log,meta,expected,session)
            if table is source:
                scope['messages']+=messages
                continue
            scope['nested_links']+=3
            for error,blob,record,index in [
                ('changed_byte',bytes([log[0]^1])+log[1:],meta,row),
                ('missing_message',log,dict(meta,messages=meta['messages'][1:]),row),
                ('copied_digest_as_original',log,dict(meta,stdout_sha256=row['candidate_sha256']),row),
                ('original_as_copy',data[source[path]],meta,row)]:
                try:
                    validate(blob,record,index,session)
                except AssertionError:
                    negative[error]+=1
                else:
                    raise AssertionError((error,session))
    assert seen==ledger.keys() and len(negative)==4 and set(negative.values())=={197}
    for record in scopes.values():
        counts.update(record)
    assert counts['outputs']==197 and counts['report_links']==622 and counts['nested_links']==591
    # Compare independently enumerated fields with the original literal digest scan.
    inventory=tree(bound['prior'])
    assert inventory==source
    impacted=[tuple(json.loads(line)) for line in (dest.parent/'impacted.jsonl').read_bytes().splitlines()]
    assert len(impacted)==len(set(impacted))==prior['initial']['dependencies']['link_pairs']
    files=set(source.values())
    assert {pair for pair in impacted if pair[1] in files}==edges and len(edges)==1213
    summary=dict(script=digest(Path(__file__)),prior=digest(check),initial=bound['prior'],source=bound['revision'],
                 copy_tree=bound['tree'],compared=len(ledger),links=len(edges),counts=counts,runs=scopes,
                 rejected=negative,original_reports_unchanged=len(reports),ran_workers=False)
    write(Path(__file__).with_suffix('.json'),summary)
    print(counts,negative)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    review(Path(sys.argv[1]).resolve(strict=True))
