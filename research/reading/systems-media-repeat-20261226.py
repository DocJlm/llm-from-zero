"""Check that parallel observations never change the original count of unique media locations."""
from collections import Counter
from importlib import import_module
from pathlib import Path
import json

import systems_media_evidence as m

base=import_module('systems-media-reconciliation-20261214')
SELF=Path(__file__).resolve()
AUDIT='systems-media-reconciliation-20261214.json'
CHECK='0096f8fca2a298d99e11d947178e67fca5d389a24f73909334deb0d6b7ab9a2d'
LATER=[
    "all-in-rag-setup-20261226",
    "hello-agents-workflows-20261226",
    "hello-agents-source-fields-20261226",
    "hello-agents-context-20261226",
    "hello-agents-metric-versions-20261226",
    "hello-agents-project-figures-20261226"
]
FORK='all-in-rag-food-20261214.json'


def sha(p):
    return m.digest(p.read_bytes())


def positions(notes,table):
    result={}
    for file,h in notes.items():
        p=m.D/file
        assert Path(file).name==file and sha(p)==h
        for row in m.rows(p):
            i=row['row']
            assert type(i) is int and i in table and i not in result
            assert table[i]['path']==row['path'] and row['role'].strip() and row['note'].strip()
            result[i]=file
    return result


def run():
    assert sha(m.MAN/AUDIT)==CHECK
    audit=m.read(m.MAN/AUDIT)
    assert audit['script']==sha(base.HERE) and audit['last']==base.HASH
    assert sha(m.TABLE)==audit['media_sha256'] and sha(m.COVERAGE)==audit['coverage_sha256']
    table=dict(enumerate(m.rows(m.TABLE),1))
    target={i:r for i,r in table.items() if r['reading_status']=='unrecorded'}
    tail=m.MAN/(base.LAST+'.json')
    assert sha(tail)==base.HASH
    receipts=m.read(tail)['progress']['notes']
    first=m.read(m.MAN/FORK)['progress']['notes']
    assert len(receipts)==79 and len(first)==68
    assert list(receipts.items())[:68]==list(first.items())
    assert all(sha(m.MAN/r['file'])==r['sha256'] for r in audit['stages'])
    assert audit['stages'][-1]['file']==tail.name
    original=positions(receipts,target)
    assert original.keys()==target.keys() and len(original)==2106
    assert len({r['blob_sha'] for r in target.values()})==audit['snapshot']['objects']==1793
    ids=positions(first,target)
    assert len(ids)==1809
    seen,coverage,links=set(),[],[]
    prev=FORK
    existing=list(first)
    for name in LATER:
        path=m.MAN/(name+'.json')
        doc=m.read(path)
        assert doc['previous']==dict(file=prev,sha256=sha(m.MAN/prev))
        assert doc['script']==sha(m.D/(name+'.py')) and doc['table']==sha(m.TABLE)
        if name=='hello-agents-source-fields-20261226':
            assert doc['helper']==sha(m.D/'systems_media_evidence.py')
            assert doc['cache']==sha(m.D/'systems_detached_media.py')
        else:
            assert all(sha(m.D/k)==h for k,h in doc['helpers'].items())
        for repo,version in doc['inputs'].items():
            assert version==m.tree(repo)[0]
        later=doc['progress']
        existing.append(name+'.jsonl')
        assert list(later['notes'])==existing and later==m.progress(existing,table)
        actual=positions({existing[-1]:later['notes'][existing[-1]]},target)
        assert actual.keys().isdisjoint(ids) and actual.keys().isdisjoint(seen)
        assert actual.keys()<=original.keys()
        assert len(ids)+len(seen)+len(actual)==later['paths']
        for i in sorted(actual):
            links.append(dict(row=i,initial=original[i],recheck=actual[i]))
        seen.update(actual)
        coverage.append(dict(manifest=path.name,sha256=sha(path),repeated=len(actual),
                             original_tables=Counter(original[i] for i in actual),
                             unique_after_union=len(original.keys()|seen)))
        prev=path.name
    assert len(seen)==280
    remaining=sorted(original.keys()-ids.keys()-seen)
    assert remaining==[1570,*range(2347,2361),2571,2572]
    assert sorted(i for i,r in table.items() if r['reading_status']=='partial')==audit['prior_partial']
    assert len(audit['audio_video'])==12
    assert first!=receipts and set(first)<set(receipts) and not set(receipts)<=set(existing)
    result=dict(script=sha(SELF),full_inventory=AUDIT,full_sha256=CHECK,original_end=tail.name,
                initial_reports=len(receipts),positions=len(original),distinct_objects=audit['snapshot']['objects'],
                common_prefix=FORK,common_reports=len(first),common_rows=len(ids),
                comparison=coverage,links=links,repeated_positions=len(seen),
                repeated_distinct_objects=len({target[i]['blob_sha'] for i in seen}),
                no_recheck_needed_for_coverage=[dict(row=i,initial=original[i]) for i in remaining],
                prior_partial=audit['prior_partial'],audio_video=audit['audio_video'],
                newly_covered_positions=0,additional_full_readings=0,positions_without_note=0)
    (m.MAN/(SELF.stem+'.json')).write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
    print(len(original),len(seen),result['repeated_distinct_objects'],len(remaining),len(audit['prior_partial']))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Run with assertions')
    run()
