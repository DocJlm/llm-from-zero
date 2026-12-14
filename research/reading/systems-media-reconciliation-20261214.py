"""Independent census of the original rows, immutable supplements and remaining scopes."""
from collections import Counter,defaultdict
from hashlib import sha1,sha256
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

import systems_detached_media as cache

HERE = Path(__file__).resolve()
D = HERE.parent
MAN = D.parent/'manifests'
ROOT = D.parents[1]
TABLE = D/'systems-corpus-media-audit.jsonl'
ALL = D/'systems-corpus-coverage-audit.jsonl'
LAST = 'hello-agents-workflows-20261214'
HASH = 'b8325a8ce115d0ff8616b9151a781dc81efebd903ec3371e5adbf41a06a77f0c'


def digest(raw):
    return sha256(raw).hexdigest()


def file_hash(path):
    return digest(path.read_bytes())


def read(p):
    return json.loads(p.read_bytes())


def rows(p):
    return [json.loads(line) for line in p.read_bytes().splitlines()]


def key(r):
    return r['repository'],r['path']


def counts(items):
    return dict(sorted(Counter(items).items()))


def validate(entries,target):
    groups = defaultdict(list)
    seen = set()
    for n,record in entries:
        i = record['row']
        assert type(i) is int and i in target and i not in seen
        assert record['path']==target[i]['path']
        assert record['note'].strip() and record['role'].strip()
        groups[target[i]['blob_sha']].append(i)
        seen.add(i)
    assert seen==target.keys()
    return groups


def malformed(entries,target):
    name,first = entries[0]
    failures = []
    for kind,bad in [('repeat',entries+entries[:1]),('absent',entries[1:]),
                     ('path',[(name,dict(first,path='?'))]+entries[1:]),
                     ('note',[(name,dict(first,note=' '))]+entries[1:]),
                     ('row',[(name,dict(first,row=-1))]+entries[1:])]:
        try:
            validate(bad,target)
        except AssertionError:
            failures.append(kind)
        else:
            raise ValueError(kind)
    return failures


def stages(notes,sizes):
    seen = []
    for path in MAN.glob('*2026121[34].json'):
        if not path.name.startswith(('self-','hello-agents-','llm-','handy-ollama-','cookbook-','all-in-rag-')):
            continue
        doc = read(path)
        progress = doc.get('progress',doc.get('ledger_progress'))
        if not isinstance(progress,dict) or 'notes' not in progress:
            continue
        fields = progress['notes']
        length = len(fields)
        assert list(fields)==list(notes)[:length],path
        if isinstance(fields,dict):
            assert fields=={n:notes[n] for n in fields}
        else:
            assert length<=4
        subtotal = sum(sizes[n] for n in fields)
        assert subtotal==progress['paths']
        assert 2106-subtotal==progress.get('outside',progress.get('paths_outside_supplement'))
        script = D/(path.stem+'.py')
        assert file_hash(script)==doc['script'],script
        ref = doc.get('previous')
        prev = ref['file'] if isinstance(ref,dict) else None
        if prev:
            assert file_hash(MAN/prev)==ref['sha256']
        seen.append(dict(file=path.name,sha256=file_hash(path),entries=length,total=subtotal,previous=prev))
    seen.sort(key=lambda t:t['entries'])
    assert len(seen)==64 and seen[-1]['file']==LAST+'.json'
    previous,count = None,0
    for report in seen:
        assert report['entries']-count in (1,2)
        if report['previous']:
            assert report['previous']==previous
        previous,count = report['file'],report['entries']
    return seen


def snapshot(groups,table):
    # A single local representative is sufficient only after each path has been
    # matched to its own frozen tree, including aliases from another repository.
    roots = [ROOT,cache.cache_root()]
    hashes = {}
    payloads = {}
    trees = {}
    by_oid = defaultdict(list)
    for i,r in table.items():
        by_oid[r['blob_sha']].append(i)
        repo = r['repository']
        if repo not in trees:
            manifest = read(MAN/(repo.replace('/','--')+'.json'))
            assert manifest['tree_complete']
            trees[repo] = (manifest['commit'],{f['path']:f for f in manifest['files']})
        commit,paths = trees[repo]
        orig = paths[r['path']]
        assert commit==r['commit']
        assert (r['bytes'],r['blob_sha'])==(orig['bytes'],orig['blob_sha'])
    git_bytes = 0
    for oid in sorted(groups):
        candidates = []
        for i in by_oid[oid]:
            r = table[i]
            for root in roots:
                base = (root/'.references'/r['repository']).resolve()
                file = (base/r['path']).resolve()
                assert file.is_relative_to(base)
                candidates.append(file)
        raw = next(p for p in candidates if p.is_file()).read_bytes()
        assert sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==oid
        hashes[oid] = digest(raw)
        git_bytes += len(raw)
        for i in by_oid[oid]:
            r = table[i]
            assert len(raw)==r['bytes'] and (not r['sha256'] or r['sha256']==hashes[oid])
        if raw.startswith(b'version https://git-lfs.github.com/spec/v1'):
            match = re.fullmatch(rb'version https://git-lfs.github.com/spec/v1\noid sha256:([a-f0-9]{64})\nsize (\d+)\n',raw)
            assert match
            checksum,size = match[1].decode(),int(match[2])
            file = cache.cache_root()/'.references'/'all-in-rag-food-20261214'/checksum
            assert file.stat().st_size==size and file_hash(file)==checksum
            payloads[checksum] = size
    assert len(payloads)==324 and sum(payloads.values())==99828717
    assert len(hashes)==1793 and git_bytes==587778213
    overlap = {oid:by_oid[oid] for oid in groups if len(by_oid[oid])>len(groups[oid])}
    cross = [sorted(ids) for ids in groups.values() if len({table[i]['repository'] for i in ids})>1]
    assert cross==[[1418,1553,1643,1721]] and len(overlap)==7
    return dict(objects=len(hashes),git_bytes=git_bytes,lfs=len(payloads),lfs_bytes=sum(payloads.values()),
                object_map_sha256=digest(json.dumps(hashes,sort_keys=True).encode()),
                older_overlap=overlap,cross_repository=cross)


def graph(r):
    raw = (ROOT/'.references'/r['repository']/r['path']).read_bytes()
    assert sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==r['blob_sha']
    diagram = ET.fromstring(raw)
    summary = {}
    for group in list(diagram)[2:]:
        labels = [node.text.strip() for node in group.iter('{http://www.w3.org/2000/svg}text')]
        assert len(labels)==len(group)
        summary[group.attrib['class']] = [len(labels),len(set(labels)),sum('…' in text for text in labels)]
    assert summary=={'layer relationships':[1292,20,24],'layer nodes':[120,101,15]}
    return dict(sha256=digest(raw),counts_distinct_truncated=summary)


def main():
    if not __debug__:
        raise RuntimeError('Run without -O')
    assert file_hash(MAN/(LAST+'.json'))==HASH
    original = rows(ALL)
    index = {key(row):i for i,row in enumerate(original,1)}
    assert len(index)==len(original)==6060
    table = dict(enumerate(rows(TABLE),1))
    assert len(table)==len({key(r) for r in table.values()})==2579
    assert read(D/'systems-media-map-20261213.json')['input_sha256']==file_hash(TABLE)
    covered = set()
    prior = []
    for i,r in table.items():
        pos = index[key(r)]
        covered.add(pos)
        assert all(r[k]==original[pos-1][k] for k in ['blob_sha','reading_status','commit','bytes'])
        if r['reading_status']=='partial':
            record = rows(D/r['ledger'])[r['ledger_line']-1]
            assert key(record)==key(r) and record['status']=='partial'
            prior.append(i)
    assert len(prior)==12
    target = {i:r for i,r in table.items() if r['reading_status']=='unrecorded'}
    notes = read(MAN/(LAST+'.json'))['progress']['notes']
    entries,sizes = [],{}
    for n,check in notes.items():
        assert Path(n).name==n and file_hash(D/n)==check
        data = rows(D/n)
        sizes[n] = len(data)
        entries.extend((n,item) for item in data)
    assert len(notes)==79 and len(target)==len(entries)==2106
    groups = validate(entries,target)
    by_repo = {}
    for repo in sorted({r['repository'] for r in target.values()}):
        ids = [i for i,r in target.items() if r['repository']==repo]
        by_repo[repo] = [len(ids),len({target[i]['blob_sha'] for i in ids})]
    rest = {i:r for i,r in enumerate(original,1) if i not in covered and r['reading_status']=='unrecorded'}
    assert len(rest)==372 and all(r['reading_status']!='partial' for i,r in enumerate(original,1) if i not in covered)
    detail = {}
    for repo in sorted({r['repository'] for r in rest.values()}):
        ids = [i for i,r in rest.items() if r['repository']==repo]
        detail[repo] = dict(rows_in_coverage=ids,by_suffix=counts(Path(rest[i]['path']).suffix for i in ids))
    report = dict(coverage_sha256=file_hash(ALL),media_sha256=file_hash(TABLE),script=file_hash(HERE),
                  helper=file_hash(Path(cache.__file__)),last=HASH,files=len(notes),rejected=malformed(entries,target),
                  paths=len(entries),per_repo_paths_objects=by_repo,prior_partial=prior,
                  audio_video=[i for i,r in target.items() if r['pending_role'].startswith('audio_video')],
                  stages=stages(notes,sizes),snapshot=snapshot(groups,table),graph_2163=graph(table[2163]),
                  nonmedia_original_gaps=detail)
    result = (json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode()
    (MAN/(HERE.stem+'.json')).write_bytes(result)
    print(len(entries),len(groups),len(prior),len(rest),digest(result))


if __name__=='__main__':
    main()
