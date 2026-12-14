"""Cross-check provenance, search, transfer and link reports after a complete local rehearsal."""
from hashlib import sha1
from importlib import import_module
from pathlib import Path
import sys

from part17_reader_zip import HERE,ROOT,digest,read,write

PREFIX='tables-'
proofs={}
def load(name):
    file=HERE/(PREFIX+name+'.json')
    proofs[name]=digest(file)
    return read(file)


def check(work):
    assert __debug__
    reviewed=load('checked')
    head=reviewed['commit']
    assert digest(HERE/'tables-site.py')==reviewed['driver']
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
    assert len(entry['responses'])==8
    assert sorted(row['url'] for row in entry['responses'])==sorted(set(u for u,_,_ in entry['source']))
    for row in entry['responses']:
        assert row['status']==200 and row['found']
        if row['url'] in CODE:
            assert row['raw']['status']==200 and row['blob']==CODE[row['url']]
    visual=reviewed['visual']
    assert [visual[k] for k in ('sets','each','checked_states')]==[4,12,64]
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
                verified_external_delta=9,visual=reviewed['visual'],http_bytes=packed['transferred'])


CODE={
    "https://github.com/huggingface/transformers/blob/v4.57.3/src/transformers/trainer.py": "3bfb72b4eaf52dbf37b3bfdcab10531d484ddf13",
    "https://github.com/huggingface/peft/blob/v0.17.1/src/peft/tuners/tuners_utils.py": "1005b8e3a88e76ce5f749be3ef379220e020bb79"
}


def external(work,prior,proxy):
    from collections import Counter
    fetcher=import_module('weights-full-external')
    catalog=[r for r in read(fetcher.scan.CAT) if r['id'] in {
        'course-token-embeddings','course-training-stability','course-lora-low-rank-updates'}]
    assert len(catalog)==3 and __debug__
    def positions(root,k):
        return Counter((url,f,p) for url,uses in fetcher.scan.links(root,k,catalog).items()
                       if not fetcher.scan.own(url) for p,f in uses)
    old=positions(prior,'normal')
    actual=positions(work,'normal')
    assert actual==positions(work,'pages') and not old-actual
    added=sorted((actual-old).elements())
    urls=sorted({u for u,_,_ in added})
    assert len(added)==9 and len(urls)==8 and set(CODE)<=set(urls)
    results=[]
    for url in urls:
        marker=url.rsplit('/',1)[1] if '/tree/' not in url else 'model.safetensors'
        fetcher.pages[url]=marker
        row,_=fetcher.fetch(url,proxy)
        print(url.split('/')[3:5],row.get('status'),row.get('found'),flush=True)
        assert row.get('found'),row
        if url in CODE:
            address=url.replace('github.com','raw.githubusercontent.com').replace('/blob/','/')
            raw,b=fetcher.fetch(address,proxy,True)
            assert b,raw
            expected=sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
            assert expected==CODE[url]
            lines=b.decode().splitlines()
            if url.endswith('trainer.py'):
                assert 'args.logging_nan_inf_filter' in lines[2676] and 'round(tr_loss_scalar' in lines[3204]
                receipt=read(ROOT/'research/manifests/self-yuan-index-20261214.json')
                assert raw['sha256']==receipt['evidence']['logging']['source']
            else:
                assert 'def check_target_module_exists' in lines[1223] and 'key.endswith' in lines[1260]
                from zipfile import ZipFile
                path=ROOT/'.references/self-spatial-yi-20261214/peft-0.17.1-py3-none-any.whl'
                with ZipFile(path) as wheel:
                    assert b==wheel.read('peft/tuners/tuners_utils.py')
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
