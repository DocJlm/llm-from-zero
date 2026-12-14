"""Cross-check provenance, search, transfer and link reports after a complete local rehearsal."""
from hashlib import sha1
from urllib.parse import unquote
import json
from importlib import import_module
from pathlib import Path
import sys

from part17_reader_zip import HERE,ROOT,digest,read,write

PREFIX='routes-'
proofs={}
def load(name):
    file=HERE/(PREFIX+name+'.json')
    proofs[name]=digest(file)
    return read(file)


def check(work):
    assert __debug__
    reviewed=load('checked')
    head=reviewed['commit']
    assert digest(HERE/'routes-site.py')==reviewed['driver']
    assert all(digest(HERE/k)==v for k,v in reviewed['inputs'].items())
    packed=load('transport')
    manifest=packed['prepared']
    site=manifest['site']
    inventory=manifest['tree_deployed']
    reader=packed['reader']
    assert manifest['commit']==reader['commit']==head
    assert not any((manifest['uploaded'],manifest['deployable'],packed['uploaded'],reader['online']))
    assert manifest['rehearsal'] and manifest['tag']==reader['tag']=='first-edition-rehearsal'
    assert manifest['driver']==digest(HERE/'preview-transport.py')
    assert manifest['consumer']==digest(ROOT/'publishing/site_release.py')
    assert manifest['packer']==digest(HERE/'pages-payload.py')
    assert reader['checker']==digest(ROOT/'publishing/check_site.py')
    assert manifest['review_sha256']==proofs['checked']
    assert manifest['preview_sha256']==digest(work/'pages-preview.json')
    assert manifest['physical']['files']+manifest['mapped']['files']==manifest['logical']['files']
    assert inventory==packed['read_back']
    assert site['files']==inventory['files']==reader['checks']+packed['other']['files']
    assert site['bytes']==inventory['bytes']==sum(reader['bytes'].values())+packed['other']['bytes']
    assert site['local']==169 and site['remote']==manifest['release']['files']==29
    assert packed['transferred']==manifest['gzip_bytes']+manifest['release']['bytes']
    assert packed['local_http_responses']==1+site['remote']
    assert reader['transport']==manifest['gzip_sha256'] and manifest['gzip_bytes']>0
    assert packed['tests']==11
    assert packed['lint']==read(HERE/'reader-links-transport.json')['lint']
    for key,value in packed['files'].items():
        parent=ROOT/('.github/workflows' if key=='pages.yml' else 'publishing')
        assert digest(parent/key)==value
    entry=load('external')
    assert entry['commit']==head and entry['source']==reviewed['added_external_placements']
    assert entry['fetch_driver']==digest(HERE/'weights-full-external.py')
    assert entry['driver']==digest(Path(__file__))
    assert len(entry['responses'])==3
    assert sorted(row['url'] for row in entry['responses'])==sorted(set(u for u,_,_ in entry['source']))
    for row in entry['responses']:
        assert row['status']==200 and row['found']
        if unquote(row['url']) in CODE:
            assert digest(ROOT/'research/manifests'/row['manifest'])==row['pin']
            assert row['raw']['status']==200 and row['blob']==CODE[unquote(row['url'])]
    visual=reviewed['visual']
    assert [visual[k] for k in ('sets','each','checked_states')]==[4,12,256]
    assert visual['exact']+len(visual['variations'])==36
    excluded=manifest['excluded']
    assert set(excluded)=={'labs/145-expert-cache/.gitignore','labs/146-mode-boundaries/.gitignore'}
    for key,(size,sha) in excluded.items():
        f=ROOT/'docs/public'/key
        assert size==f.stat().st_size and digest(f)==sha
    logical=reviewed['pages']['local_build']['logical']
    assert site['files']+len(excluded)==logical['files']==manifest['logical']['files']
    assert site['bytes']+sum(pair[0] for pair in excluded.values())==logical['bytes']==manifest['logical']['bytes']
    assert load('postings')['pages']['verified']==load('postings')['normal']['verified']
    assert load('index')['added']==[t['first'] for t in load('search')['targets'][-3:]]
    return dict(commit=head,inputs=proofs,driver=digest(Path(__file__)),uploaded=False,release=False,
                restored=inventory,local_gets=reader['checks']+packed['other']['files'],
                verified_external_delta=3,visual=reviewed['visual'],http_bytes=packed['transferred'])


CODE={
    "https://github.com/datawhalechina/all-in-rag/blob/583a61b09869bc3afc4552289171f6ec188f2c76/data/C9/cypher/neo4j_import.cypher": "e278f577a3f238ee8c1c0493a07fbac59dfdbcb3",
    "https://github.com/datawhalechina/llm-universe/blob/77beb748047e8a0d8ff708716606a8e0b132dc45/notebook/C7 高级 RAG 技巧/2. 数据处理/附分块方法评估.ipynb": "e683d03928f2908882283de8d60d58faa5950d70",
    "https://github.com/datawhalechina/hello-gpu/blob/9abf09618682c9c65ad5dfe288ceb9fa06a8e315/code/part2-kernels/chapter9/reduction_hip.hip": "180415a579e5f87e6f66333d9163469a504cacac"
}


def external(work,prior,proxy):
    from collections import Counter
    fetcher=import_module('weights-full-external')
    catalog=[r for r in read(fetcher.scan.CAT) if r['id'] in {
        'course-training-profiling','course-retrieval-answer-evaluation','lab-graph-paths'}]
    assert len(catalog)==3 and __debug__
    def positions(root,k):
        return Counter((url,f,p) for url,uses in fetcher.scan.links(root,k,catalog).items()
                       if not fetcher.scan.own(url) for p,f in uses)
    old=positions(prior,'normal')
    actual=positions(work,'normal')
    assert actual==positions(work,'pages') and not old-actual
    added=sorted((actual-old).elements())
    urls=sorted({u for u,_,_ in added})
    assert len(added)==3 and len(urls)==3 and set(CODE)==set(map(unquote,urls)),added
    results=[]
    for url in urls:
        marker=unquote(url.rsplit('/',1)[1])
        fetcher.pages[url]=marker
        row,_=fetcher.fetch(url,proxy)
        print(url.split('/')[3:5],row.get('status'),row.get('found'),flush=True)
        assert row.get('found'),row
        if unquote(url) in CODE:
            address=url.replace('github.com','raw.githubusercontent.com').replace('/blob/','/')
            raw,b=fetcher.fetch(address,proxy,True)
            assert b,raw
            expected=sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
            assert expected==CODE[unquote(url)]
            lines=b.decode().splitlines()
            if url.endswith('.cypher'):
                assert 's2.stepNumber = s1.stepNumber + 1' in lines[289]
                assert '[:NEXT_STEP' in lines[290]
                page,num='all-in-rag-step-order-20261214',4005
            elif url.endswith('.ipynb'):
                cell=''.join(json.loads(b)['cells'][5]['source'])
                assert 'calculat_recall' in cell and 'page_num' in cell
                page,num='systems-score-sheets-20261214',2697
            else:
                assert all('hipLaunchKernelGGL(local_wave_partial_kernel,' in lines[i-1] for i in [245,248])
                page,num='hello-gpu-profile-tables-20261214',160
            source=ROOT/'research/manifests'/(page+'.json')
            item,=[v for v in read(source)['checked'] if v['row']==num]
            assert raw['sha256']==item['sha256'] and expected==item['git']
            row.update(manifest=source.name,pin=digest(source))
            row.update(raw=raw,blob=expected)
        results.append(row)
    head=read(work/'normal.json')['revision']
    assert read(work/'pages.json')['revision']==head
    write(HERE/(PREFIX+'external.json'),dict(commit=head,source=added,driver=digest(Path(__file__)),
          fetch_driver=digest(HERE/'weights-full-external.py'),responses=results))


if __name__=='__main__':
    if sys.argv[1]=='external':
        external(Path(sys.argv[2]),Path(sys.argv[3]),sys.argv[4] if len(sys.argv)>4 else None)
    else:
        result=check(Path(sys.argv[1]).resolve(strict=True))
        write(HERE/(PREFIX+'joined.json'),result)
        print(result)
