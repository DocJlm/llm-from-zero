"""Cross-check provenance, search, transfer and link reports after a complete local rehearsal."""
from collections import Counter
from pathlib import Path
import sys
from PIL import Image,ImageChops

from part17_reader_zip import HERE,ROOT,digest,read,write

PREFIX='weights-'
proofs={}
def load(name):
    file=HERE/(PREFIX+name+'.json')
    proofs[name]=digest(file)
    return read(file)


def check(work):
    assert __debug__
    reviewed=load('checked')
    head=reviewed['commit']
    assert digest(HERE/'weights-full-check.py')==reviewed['driver']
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
    source=load('external')
    assert source['commit']==head and source['previous']==load('index')['previous']
    assert source['driver']==digest(HERE/'weights-full-external.py')
    assert source['previous_evidence']==digest(HERE/'graph-paths-external.json')
    assert source['prior_placements']+source['added_placements']==reviewed['pages']['external_placements']
    assert sum(use['count'] for item in source['observations'] for use in item['uses'])==11
    assert len(source['observations'])==8 and len(source['retried'])==2
    assert {o['url'] for o in source['retried']}=={o['url'] for o in
            read(HERE/'graph-paths-external.json')['observations'] if o.get('error')}
    for item in [*source['observations'],*source['retried']]:
        assert item['status']==200
        assert item['same_pdf'] if item.get('pdf') else item['found']
        if 'expected_blob' in item:
            assert item['raw']['blob']==item['expected_blob'] and item['raw']['fragment_verified']
    assert sum('expected_blob' in item for item in source['observations'])==4
    weight_images={}
    total=0
    snapshots=[]
    for mode in ('normal','pages'):
        row=load('browser-'+mode)
        assert row['driver']==digest(HERE/'weights-full.py') and row['script']==digest(HERE/'joined-book.js')
        snapshots.extend(row['report']['runs'])
        for r in row['controls']['report']['results']:
            total+=sum(case['states'] for case in r['checked'])
            for f,v in r['shots'].items():
                assert digest(work/f)==v
                key=f.removeprefix(mode+'-')
                assert weight_images.setdefault(key,v)==v
    assert total==976 and len(weight_images)==4
    controls=load('controls')
    assert controls['commit']==head and controls['local_only']
    assert controls['driver']==digest(HERE/'weights-controls.py')
    assert controls['server']==digest(HERE/'weights-full.py')
    earlier=0
    for kind in ('normal','pages'):
        assert controls['stamp'][kind]==digest(work/(kind+'-preview.json'))
        rows=controls['observations'][kind]
        assert set(rows)=={'precision','boundaries','candidates','roles','adapters','optimizer'}
        for key,exercise in rows.items():
            assert all(digest(HERE/n)==v for n,v in exercise['inputs'].items())
            assert not exercise['compared_with_partial'] and not exercise['report']['errors']
            saved=read(HERE/f'{key}-ui-{kind}.json')['report']
            assert exercise['report']==saved
            for item in exercise['report']['results']:
                earlier+=sum(c['states'] for c in item['checked'])
                assert all(digest(work/('exercise-'+key)/n)==v for n,v in item['shots'].items())
    assert earlier==640
    differences=[]
    for a,b in zip(snapshots[:2],snapshots[2:],strict=True):
        assert a['width']==b['width'] and a['downloads']==b['downloads']
        assert a['queries']==b['queries'] and a['visits']==b['visits']
        for key,v in a['screens'].items():
            name=key.removeprefix('normal-')
            if b['screens']['pages-'+name]!=v:
                pair=[Image.open(work/(mode+'-'+name)).convert('RGB') for mode in ('normal','pages')]
                assert pair[0].size==pair[1].size
                diff=ImageChops.difference(*pair)
                differences.append(dict(name=name,box=diff.getbbox(),pixels=sum(v!=(0,0,0) for v in diff.getdata())))
    return dict(commit=head,inputs=proofs,driver=digest(Path(__file__)),uploaded=False,release=False,
                observations=len(source['observations']),retried=len(source['retried']),
                browser=Counter({k:sum(len(r[k]) for r in snapshots) for k in ['downloads','queries','visits','screens']}),
                repeated_weight_cases=total,other_cases=earlier,weights_paired=weight_images,nonidentical_images=differences,
                local_gets=site['files'],restored=packed['read_back'])


if __name__=='__main__':
    result=check(Path(sys.argv[1]).resolve(strict=True))
    write(HERE/(PREFIX+'joined.json'),result)
    print(result)
