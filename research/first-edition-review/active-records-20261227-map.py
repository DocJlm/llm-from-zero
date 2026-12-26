"""Derive a small path-bound table for offline readers from the checked, private projection."""
from pathlib import Path
from importlib import import_module
import json
import sys
import reader_active_records as active
import reader_lab92_chain as chain
from part17_reader_zip import ROOT,HERE,digest,read

sha=active.sha
git=active.b.git
lab=import_module('history-projection-20261226-lab94')
OUT=HERE/'record-copies-v1.json'


def generate(folder):
    evidence=read(HERE/'history-projection-20261226-lab94.json')
    assert digest(folder/'history-projection-20261226-lab94.json')==evidence['proof']
    proof=read(folder/'history-projection-20261226-lab94.json')
    assert digest(folder/'reader-versions.json')=='3796c48e1c879adf495f4b3f7b7335c3d3303a0802b728e5cfc18feae5a5f4bf'
    versions=read(folder/'reader-versions.json')
    assert proof['tip']==versions['tip']==evidence['tip']
    assert proof['source']==versions['source']==evidence['source']
    runs={r['run']:dict(report=r['top'],files=r['members'],sessions=r['counts']['sessions'],
                        status=r['status'],copies={}) for r in evidence['runs']}
    for row in proof['affected']:
        if row['field']!='artifact':continue
        run,relative=row['path'].removeprefix(lab.BASE).split('/',1)
        assert row['record']==lab.BASE+run+'/report.json'
        index=runs[run]['copies']
        assert relative not in index and row['original'][0]==row['candidate'][0]
        ref=versions['items'][row['original'][1]]
        assert row['path'] in ref['files'] and ref['copy']==row['candidate'][1]
        index[relative]=row['candidate'][1]
    assert sum(len(r['copies']) for r in runs.values())==622
    assert digest(HERE/'history-projection-20261226-pages.json')=='aceb958f05bf94e115bd2a70301b855e8343500671e216583e7a75ce9c090dfa'
    edges=[dict(report=p['report'],path=p['original_file'],fields=p['fields'],
                use='current' if i in (0,1,2,3,4,8,9,11,19) else 'historical')
           for i,p in enumerate(active.BOOK)]
    for item in read(HERE/'history-projection-20261226-pages.json')['results']:
        if item['use']=='execution_source':
            edges.append(dict(report=item['record'],path=item['path'],fields=['source_record_sha256'],use='historical'))
    assert len(edges)==23
    packages={chain.REPORT:chain.archived(ROOT/'docs/public'/chain.ARCHIVE)[chain.REPORT]}
    for n in active.GROUPS:
        subset,_=active.checked(ROOT/active.archive(n),n)
        packages.update({k:v for k,v in subset.items() if k in active.REPORTS})
    assert len(packages)==5
    files={}
    for key in sorted({e[k] for e in edges for k in ('report','path')}):
        old=git(ROOT,'show',active.BASE+':'+key)
        raw=git(folder/'candidate.git','show',versions['tip']+':'+key)
        if key in packages:
            assert raw!=packages[key]
            raw=packages[key]
        if key in {e['path'] for e in edges}:
            version=versions['items'][sha(old)]
            assert key in version['files'] and sha(raw)==version['copy']
        assert len(raw)==len(old)
        files[key]=dict(bytes=len(old),author=sha(old),reader=sha(raw))
    return dict(schema=1,lab94=runs,files=files,links=edges)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    data=generate(Path(sys.argv[1]).resolve(strict=True))
    body=(json.dumps(data,ensure_ascii=False,indent=2,sort_keys=True)+'\n').encode()
    if OUT.exists():assert body==OUT.read_bytes()
    else:OUT.write_bytes(body)
    print(len(body),sha(body),len(data['files']),len(data['links']))
