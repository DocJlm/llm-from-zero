"""Verify the meanings of all indexed path/digest pairs in docs, scripts and tests at the trial tip."""
from collections import Counter
from hashlib import sha256
from importlib import import_module
from pathlib import Path, PurePosixPath
import json
import sys

from part17_reader_zip import ROOT, HERE, digest, read, write

SELF=Path(__file__).resolve()
links=import_module('history-projection-20261226-links')
trial=links.trial
PIN=HERE/'history-projection-20261226.json'
TEST='tests/lab-downloads.test.mjs'
PLAN='scripts/pages-downloads.json'
ASR='docs/.vitepress/theme/data/evidence-asr.json'
NOTICE='docs/public/notices/reader-versions.txt'


def catalog(repo,commit):
    raw=trial.git(repo,'ls-tree','-r','-z',commit)
    return {n.decode():meta.split()[-1].decode() for meta,n in
            (r.split(b'\t',1) for r in raw.split(b'\0')[:-1])}


def content(repo,tree,name):
    h=tree[name]
    [(oid,kind,raw)]=links.groups(repo,{h})
    assert oid==h and kind=='blob'
    return raw


def verify(repo,tree,name,sha,length=None):
    raw=content(repo,tree,name)
    assert sha256(raw).hexdigest()==sha,(name,sha)
    assert length is None or length==len(raw)
    return len(raw)


def objects(data):
    if isinstance(data,dict):
        yield data
        for v in data.values():
            yield from objects(v)
    if isinstance(data,list):
        for v in data:
            yield from objects(v)


def inspect(work):
    repo=work/'candidate.git'
    pin=read(PIN)
    for name,h in pin['tools'].items():
        assert digest(HERE/name)==h
    assert digest(work/'reader-versions.json')==pin['links']['version_table']
    assert digest(work/'citation-map.json')==pin['links']['references']
    index=read(work/'citation-map.json')
    versions=read(work/'reader-versions.json')
    table=versions['items']
    assert versions['tip']==pin['graph']['tip']==trial.git(repo,'rev-parse',trial.REF).decode().strip()
    assert versions['source']==pin['source']==trial.PIN
    old=catalog(ROOT,trial.PIN)
    new=catalog(repo,versions['tip'])
    selected={(n,label,h) for n,oid in new.items() if n.startswith(('docs/','scripts/','tests/'))
              for label,by_oid in index.items() for h in by_oid.get(oid,[])}
    assert len(selected)==33 and len({row[0] for row in selected})==17
    inputs={n:content(repo,new,n).decode('utf8') for n in sorted({row[0] for row in selected})}
    previous=json.loads(inputs[PLAN])['history']
    hits=[]
    for name,label,h in sorted(selected):
        source=inputs[name]
        assert h in source
        info=dict(record=name,category=label,reference=h)
        if name==ASR:
            assert label=='omitted' and table[h]['copy'] is None
            [item]=[k for k,v in json.loads(source).items() if v['original_sha256']==h]
            assert item in ('B5','B6') and len(table[h]['files'])==4
            assert all(f in old and f not in new and f.endswith('.wav') for f in table[h]['files'])
            info.update(use='asr_input_identity',sample=item,absent=len(table[h]['files']))
        elif name==NOTICE:
            assert label=='original'
            path,revision,original=source.split(h)[0].splitlines()[-3:]
            assert original.strip()=='原包' and revision.strip().startswith('路径修订版')
            target='docs/public/'+path
            expected=revision.split()[-1]
            assert target not in table[h]['files'] and expected!=table[h]['copy']
            assert all(v.startswith('output/playwright/') for v in table[h]['files'])
            for other in table[h]['files']:
                verify(ROOT,old,other,h)
                verify(repo,new,other,table[h]['copy'])
            info.update(use='previous_download',path=target,current=expected,
                        bytes=verify(repo,new,target,expected),other_copy=table[h]['copy'])
        elif name in (TEST,PLAN):
            [item]=[x for x in previous if h==x.get('previousSha256' if label=='original' else 'sha256')]
            file='docs/public/'+item['path']
            prev=item['previousSha256']
            assert file in table[prev]['files'] and table[prev]['copy']==item['sha256']
            verify(ROOT,old,file,prev)
            if name==TEST:
                assert label=='original' and "['"+PurePosixPath(file).name+"','"+prev+"']" in source
                assert "assert.equal(before.kind,'retired')" in source
                use='retired_test'
            else:
                use='previous_sha256' if label=='original' else 'history_sha256'
            info.update(use=use,path=file,current=item['sha256'],
                        bytes=verify(repo,new,file,item['sha256'],item['bytes']))
        elif name.endswith('/execution-summary-v1.json'):
            assert label=='original'
            data=json.loads(source)
            [target]=table[h]['files']
            assert target in ('research/proof-population-online-v1/outside-check.json',
                              'research/expert-cache-lab-v1/portability-check.json')
            assert data['source_record_sha256']==h
            if '/144-' in name:
                assert data['source_record']==target
            else:
                assert '/145-' in name and 'source_record' not in data
            verify(ROOT,old,target,h)
            current=table[h]['copy']
            info.update(use='execution_source',path=target,current=current,
                        has_explicit_path='source_record' in data,bytes=verify(repo,new,target,current))
        elif name.endswith('.txt'):
            assert label=='copy' and '/SHA256SUMS' in name
            [line]=[row for row in source.splitlines() if row.startswith(h+' ')]
            target=str(PurePosixPath(name).parent/line.split(maxsplit=1)[1])
            info.update(use='download_checksum',path=target,bytes=verify(repo,new,target,h))
        else:
            assert label=='copy' and name.endswith('.json')
            [meta]=[r for r in objects(json.loads(source)) if r.get('sha256')==h]
            target=meta['path']
            info.update(use='manifest_or_example',path=target,bytes=verify(repo,new,target,h,meta['bytes']))
        hits.append(info)
    summary=Counter(x['use'] for x in hits)
    assert summary==dict(previous_download=4,asr_input_identity=2,execution_source=2,
                         retired_test=4,previous_sha256=4,history_sha256=4,download_checksum=7,manifest_or_example=6)
    assert len({x['path'] for x in hits if x['use']=='previous_download'})==4
    report=dict(program=digest(SELF),pin=digest(PIN),source=trial.PIN,tip=versions['tip'],
                scope=['docs','scripts','tests'],records=len(inputs),pairs=len(hits),
                summary=dict(summary),results=hits,uploaded=False)
    write(SELF.with_suffix('.json'),report)
    print(len(inputs),len(hits),dict(summary))


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=2:
        raise SystemExit('Provide one local projection directory and enable assertions')
    inspect(Path(sys.argv[1]).resolve(strict=True))
