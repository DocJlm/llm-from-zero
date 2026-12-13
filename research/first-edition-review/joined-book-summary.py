"""Cross-check provenance, search, transfer and link reports after a complete local rehearsal."""
from collections import Counter
import json
from pathlib import Path
import sys

from part17_reader_zip import HERE,ROOT,digest,read,write

PREFIX='graph-paths-'
proofs={}
def load(name):
    file=HERE/(PREFIX+name+'.json')
    proofs[name]=digest(file)
    return read(file)


def check(work):
    assert __debug__
    reviewed=load('checked')
    head=reviewed['commit']
    assert digest(HERE/'joined-book-check.py')==reviewed['driver']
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
    assert site['files']==inventory['files']==reader['checks']+packed['other']['files']==6257
    assert site['bytes']==inventory['bytes']==sum(reader['bytes'].values())+packed['other']['bytes']
    assert site['local']==169 and site['remote']==manifest['release']['files']==29
    assert packed['transferred']==manifest['gzip_bytes']+manifest['release']['bytes']
    assert packed['local_http_responses']==1+site['remote']
    assert manifest['scratch']['measured_bytes']==manifest['gzip_bytes']
    assert manifest['scratch']['measured_tar']==manifest['tar_bytes']
    assert manifest['scratch']['measured_sha256']==reader['transport']==manifest['gzip_sha256']
    assert packed['tests']==11
    assert packed['lint']==read(HERE/'reader-links-transport.json')['lint']
    for key,value in packed['files'].items():
        parent=ROOT/('.github/workflows' if key=='pages.yml' else 'publishing')
        assert digest(parent/key)==value
    source=load('external')
    follow=load('external-retry')
    assert source['commit']==follow['commit']==head and follow['prior']==proofs['external']
    assert source['driver']==digest(HERE/'joined-book-external.py')
    assert follow['driver']==digest(HERE/'joined-book-retry.py')
    assert source['prior_placements']+source['added_placements']==reviewed['pages']['external_placements']
    assert sum(use['count'] for item in source['observations'] for use in item['uses'])==28
    failures=[]
    for item in source['observations']:
        if item.get('error'):
            assert item['error']=='ReadTimeout'
            attempts=[x for x in follow['observations'] if x['url']==item['url']]
            assert {x['route'] for x in attempts}=={'direct','proxy'}
            assert all(x.get('error')=='ReadTimeout' for x in attempts)
            failures.append(item['url'])
        else:
            assert item['status']==200
            if item.get('pdf'):
                assert item.get('same_pdf',True) and all(1<=n<=item['pages'] for n in item['page_targets'])
            else:
                assert item['found']
    assert len(failures)==2
    snapshots=[]
    for mode in ('normal','pages'):
        row=load('browser-'+mode)
        assert row['driver']==digest(HERE/'joined-book.py') and row['script']==digest(HERE/'joined-book.js')
        snapshots.extend(row['report']['runs'])
    differences=[]
    for a,b in zip(snapshots[:2],snapshots[2:],strict=True):
        assert a['width']==b['width'] and a['downloads']==b['downloads']
        assert a['queries']==b['queries'] and a['visits']==b['visits']
        for key,v in a['screens'].items():
            name=key.removeprefix('normal-')
            if b['screens']['pages-'+name]!=v:
                differences.append(name)
    samples=work/'transfer-plain-meter.jsonl'
    raw=[json.loads(line) for line in samples.read_text('utf8').splitlines()]
    assert len(raw)>1 and all(a[0]<b[0] for a,b in zip(raw,raw[1:]))
    return dict(commit=head,inputs=proofs,driver=digest(Path(__file__)),uploaded=False,release=False,
                observations=len(source['observations']),unconfirmed=failures,
                browser=Counter({k:sum(len(r[k]) for r in snapshots) for k in ['downloads','queries','visits','screens']}),
                nonidentical_images=differences,local_gets=site['files'],restored=packed['read_back'],
                space=dict(sample_sha256=digest(samples),samples=len(raw),period_seconds=.25,
                           elapsed_seconds=raw[-1][0],min_C_free=min(r[1] for r in raw),min_D_free=min(r[2] for r in raw)))


if __name__=='__main__':
    result=check(Path(sys.argv[1]).resolve(strict=True))
    write(HERE/(PREFIX+'joined.json'),result)
    print(result)
