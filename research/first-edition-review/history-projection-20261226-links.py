"""Reconcile complete SHA-256 references and distinguish source material from distribution copies."""
from collections import Counter,defaultdict
from hashlib import sha256
from importlib import import_module
from pathlib import Path
import json
import sys

from part17_reader_zip import HERE,ROOT,digest,read,write

trial=import_module('history-projection-20261226')
SELF=Path(__file__).resolve()


def groups(source,oids):
    if not oids:
        return
    data=trial.git(source,'cat-file','--batch-check='+trial.base.FMT,
                   data=('\n'.join(sorted(oids))+'\n').encode())
    batch=[]
    size=0
    for h,t,n in map(str.split,data.decode().splitlines()):
        assert t=='blob' and h in oids and 0<=int(n)<=128*1024**2
        if batch and (size+int(n)>24*1024**2 or len(batch)==800):
            yield from trial.raw_items(source,batch)
            batch=[]
            size=0
        batch.append(h)
        size+=int(n)
    yield from trial.raw_items(source,batch)


def graph_states(work):
    target,pairs=trial.revised(work)
    steps,later=trial.edits(work.parent)
    def apply(revisions):
        current={}
        for _,changes in revisions:
            for name,_,old,_,new in changes:
                if old!=trial.ZERO:
                    assert current.pop(name)==old
                if new!=trial.ZERO:
                    assert name not in current
                    current[name]=new
        return current
    authored=apply(steps+later)
    current=apply(trial.history.transitions(trial.git(target,*trial.history.RAW[:-1],trial.REF)))
    graph=read(work/'checked-graph.json')
    assert graph['tip']==pairs[-1][1] and graph['original_files']==len(authored)
    assert graph['candidate_files']==len(current)
    changed={k for k in current if current[k]!=authored[k]}
    dropped=authored.keys()-current.keys()
    assert len(changed)==graph['modified_files'] and len(dropped)==graph['omitted_files']
    return target,authored,current,changed,dropped


def index(work,cache):
    target,before,current,changed,dropped=graph_states(work)
    cache=cache/'source-022154bf8'
    previous=read(HERE/'source-trial-review-20261214.json')['inspection']
    assert read(cache/'tree-summary.json')==previous
    assert digest(cache/'edges.jsonl')==previous['edges_sha256']
    assert digest(cache/'sha256.txt')==previous['objects_sha256']
    assert digest(Path(trial.history.source.__file__))==previous['collector']
    checksums=dict(map(str.split,(cache/'sha256.txt').read_text('ascii').splitlines()))
    assert len(checksums)==previous['objects']
    known=set(checksums)
    active=set(current.values())
    labels=defaultdict(list)
    for name,h in current.items():
        labels[h].append(name)
    # The original digest of each edited path must be checked even when its object did not exist at cache time.
    missing={before[p] for p in changed|dropped}-known
    for h,t,raw in groups(ROOT,missing):
        checksums[h]=sha256(raw).hexdigest()
    assert all(before[p] in checksums for p in changed|dropped)
    replacements=read(work/'replacements.json')
    affected={checksums[before[p]] for p in changed}
    omitted={checksums[before[p]] for p in dropped}
    assert len(omitted)==2 and not omitted&affected
    # A retired source may have become byte-identical to an unrelated still-active object.
    # Count only replacements that apply at a changed path in this tip.
    updated={replacements[before[name]]['sha256'] for name in changed}
    interests=affected|omitted|updated
    edges={}
    counts=Counter()
    with (cache/'edges.jsonl').open('rb') as f:
        for line in f:
            h,refs=json.loads(line)
            assert h in known
            if h in active:
                edges[h]=set(refs)&interests
    counts['inherited_objects']=len(active&known)
    for h,t,raw in groups(target,active-known):
        counts['reread_objects']+=1
        counts['reread_bytes']+=len(raw)
        checksums[h]=sha256(raw).hexdigest()
        if b'\0' not in raw[:8192] and not trial.history.scan.archive_type(labels[h],raw):
            edges[h]={s.decode() for s in trial.history.source.HASH.findall(raw.lower())}&interests
    assert counts['inherited_objects']+counts['reread_objects']==len(active)
    assert active<=checksums.keys()
    rows={}
    for name in sorted(changed|dropped):
        primary=checksums[before[name]]
        proposed=checksums[current[name]] if name in current else None
        if proposed:
            assert replacements[before[name]]['sha256']==proposed
            assert replacements[before[name]]['oid']==current[name]
            assert proposed!=primary
        if primary not in rows:
            rows[primary]=dict(copy=proposed,files=[])
        assert rows[primary]['copy']==proposed
        rows[primary]['files'].append(name)
    assert set(rows)==affected|omitted
    assert updated=={v['copy'] for v in rows.values() if v['copy']}
    assert not {v['copy'] for v in rows.values()} & rows.keys()
    summary={}
    book={}
    for label,hashes in [('original',affected),('omitted',omitted),('copy',updated)]:
        occurrences={k:sorted(vals&hashes) for k,vals in edges.items() if vals&hashes}
        book[label]=occurrences
        classes=Counter(path.split('/')[0] for k in occurrences for path in labels[k])
        summary[label]=dict(objects=len(occurrences),references=sum(map(len,occurrences.values())),
                            paths_by_root=classes,targets=len({s for group in occurrences.values() for s in group}))
    write(work/'reader-versions.json',dict(source=trial.PIN,tip=read(work/'checked-graph.json')['tip'],items=rows))
    write(work/'citation-map.json',book)
    verified=Counter()
    for primary,row in rows.items():
        for name in row['files']:
            if row['copy'] is None:
                assert name not in current
                verified['omitted']+=1
                continue
            # Read the actual independent export. A copy must never satisfy an original-only comparison.
            linked=work/'reader'/name
            assert linked.is_file() and linked.resolve().is_relative_to(work/'reader')
            value=digest(linked)
            assert classify(primary,row,value)=='copy'
            assert classify(primary,row,primary)=='original'
            altered=('0' if value[0]!='0' else '1')+value[1:]
            assert classify(primary,row,altered)=='mismatch'
            verified['verified_copies']+=1
            verified['altered_hash_rejected']+=1
    report=dict(version_table=digest(work/'reader-versions.json'),references=digest(work/'citation-map.json'),
                prior=previous['edges_sha256'],census=counts,edges=summary,distinct_originals=len(affected),
                distinct_copies=len({row['copy'] for row in rows.values() if row['copy']}),checks=verified,
                scope='Current tree only. Full hex SHA-256 in non-archive text. No semantic inference.')
    write(work/'checked-links.json',report)
    print(report,flush=True)


def classify(primary,record,actual):
    if actual==primary:
        return 'original'
    if record['copy'] and actual==record['copy']:
        return 'copy'
    return 'mismatch'


def lookup(work,key,file):
    summary=read(SELF.with_name(SELF.name.replace('-links.py','.json')))
    table=work/'reader-versions.json'
    assert digest(table)==summary['links']['version_table']
    version=read(table)
    assert version['source']==trial.PIN and version['tip']==summary['graph']['tip']
    rows=version['items']
    if key not in rows:
        raise SystemExit('No record for this original SHA-256')
    answer=dict(file_kind=classify(key,rows[key],digest(file)),source_sha256=key,copy_sha256=rows[key]['copy'])
    print(json.dumps(answer,indent=2))
    if answer['file_kind']=='mismatch':
        raise SystemExit(2)


if __name__=='__main__':
    if not __debug__ or len(sys.argv) not in (3,4):
        raise SystemExit('Expected WORK CACHE_PARENT or WORK ORIGINAL_SHA256 LOCAL_FILE')
    work=Path(sys.argv[1]).resolve(strict=True)
    if len(sys.argv)==3:
        index(work,Path(sys.argv[2]).resolve(strict=True))
    else:
        lookup(work,sys.argv[2],Path(sys.argv[3]).resolve(strict=True))
