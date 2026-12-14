"""Verify actual joined production renders and the two full indexes at one source commit."""
from collections import Counter
from importlib import import_module
from pathlib import Path
import re
import json
import sys

from part17_reader_zip import HERE,ROOT,digest,read,write

preview = import_module("weights-full")
scan = import_module("reader-link-http")
review = import_module("reader-link-review")
internal = import_module("production-links-20261209")
name = preview.NAME = 'tables'
head = preview.HEAD = preview.baseline.HEAD = '6966a35fd8bd587cae01e825c670a94b2e191b0d'


def check_ui(work,kind,label,stamp):
    record = read(report(f'ui-{label}-{kind}'))
    assert record['revision']==head and record['kind']==kind and not record['uploaded']
    assert record['script']==digest(HERE/'tables-ui.js') and record['runner']==digest(HERE/'tables-ui.py')
    assert record['full']==(label=='full') and record['cases']==4 and record['stamp']==digest(stamp)
    assert not record['report']['errors']
    actual=record['report']['results']
    assert [r['width'] for r in actual]==[320,1280]
    result=[]
    for row in actual:
        assert row['dark']==(row['width']==320) and row['queries']==[t['query'] for t in read(report('search-cases'))['targets'][-3:]]
        assert row['math']==75 and abs(row['returnTo']-85)<6
        cases=import_module('tables-ui').cases()
        expected=[dict(named=c['named'],unique=c['unique'],bars=True) for c in cases]
        assert row['checked']==[dict(px=px,rows=expected) for px in (17,22)]
        assert len(row['shots'])==6
        for path,value in row['shots'].items():
            assert digest(work/path)==value and path.startswith(kind+'-')
            result.append((path[len(kind):],value))
    return sorted(result)


def report(suffix):
    return HERE/(name+'-'+suffix+'.json')


def compare(work,partial,prior):
    assert __debug__
    sources = [report(n) for n in ['index','search','search-cases','downloads','pages-downloads',
                                    'assets-normal','assets-pages','postings']]
    index, search, plan, full, small, a, b, postings = map(read,sources)
    sources += [report('ui-'+scope+'-'+k) for k in ('normal','pages') for scope in ('partial','full')]
    old = HERE/'fractions-index.json'
    assert index['prior']==digest(old) and index['previous']==read(old)['commit']
    assert all(read(old)['localPreview'][k]==digest(prior/(k+'-preview.json')) for k in ['normal','pages'])
    build = index['localPreview']
    assert build['commit']==head and not build['uploaded'] and not build['deployable']
    assert build==search['localPreview'] and index['commit']==search['commit']==head
    assert build['driver']==digest(HERE/'local-book-preview.mjs')
    assert index['driver']==digest(HERE/'local-preview-index.mjs')
    assert index['added']==[t['target'] for t in plan['targets'][-3:]] and postings['commit']==head
    assert postings['driver']==digest(HERE/'compared-postings.mjs')
    assert all(digest(HERE/(key+'.json'))==sha for key,sha in postings['inputs'].items())
    assert postings['normal']['verified']==postings['pages']['verified']
    assert postings['normal']['sample']==postings['pages']['sample']
    assert search['checker']==digest(HERE/'local-preview-search.mjs')
    assert search['plan']==digest(report('search-cases')) and search['baseline']==digest(HERE/plan['baseline'])
    assert search['total']==search['identicalHitSets']==search['first16Identical']==755
    assert not search['tiedOrderChanges'] and len(search['targets'])==len(plan['targets'])==89
    for case,hit in zip(plan['targets'],search['targets'],strict=True):
        assert case==dict(query=hit['query'],target=hit['first'])
    assert len(search['empty'])==3
    spec = read(ROOT/'scripts/pages-downloads.json')
    archive = {row['path']:row for row in full['files']}
    rel = {row['path']:row for row in spec['release']}
    assert len(archive)==full['archives']==len(full['files'])==198
    assert len(rel)==29 and len(spec['history'])==20
    assert small['files']==[row for row in full['files'] if row['path'] not in rel]
    assert small['archives']==169
    for path,row in rel.items():
        assert all(archive[path][k]==row[k] for k in ('bytes','sha256'))
    checksum=(ROOT/'docs/public/labs/archive-checksums.txt').read_text('utf8').splitlines()
    assert checksum==[archive[k]['sha256']+'  '+k for k in sorted(archive)]
    notices=(ROOT/'docs/public/notices/experiment-packages.txt').read_text('utf-8-sig').split('◆ ')[1:]
    assert len(notices)==len(archive)
    for entry in notices:
        path=re.search(r'教材路径\s+(labs/.*?\.zip)\n',entry)[1]
        assert entry.startswith(Path(path).name+'\n') and archive[path]['sha256'] in entry
    catalog=read(scan.CAT)
    by_id={p['id']:p for p in catalog}
    assert len(catalog)==len(by_id)==556
    slug={p['id']:'zh-cn/'+p['slug']+'.html' for p in catalog}
    prefix=scan.OWN+'/releases/download/first-edition-rehearsal/'
    target_links={prefix+Path(p).name:set(archive[p]['from_pages']) for p in rel}
    out = dict(commit=head,driver=digest(Path(__file__)),local_only=True,deployable=False,uploaded=False)
    external=[]
    shots=[]
    for i,(kind,downloads,assets) in enumerate([('normal',full,a),('pages',small,b)]):
        receipt=work/(kind+'-preview.json')
        stamp=read(receipt)
        assert stamp['kind']==kind and not stamp['deployable'] and not stamp['uploaded']
        assert stamp['driver']==build['driver'] and stamp['commit']==head
        assert all(check['stamp']==build[kind]==digest(receipt) and check['commit']==head
                   and check['local_only'] for check in [downloads,assets])
        assert not downloads['missing'] and downloads['driver']==digest(HERE/'local-preview-downloads.py')
        assert assets['kind']==kind and assets['driver']==digest(HERE/'local-preview-assets.py')
        assert assets['checked']==len(stamp['virtual']) and assets['excluded_head_404']==49*i
        assert assets['port']==downloads['port']
        limited=partial/(kind+'.json')
        small_stamp=read(limited)
        assert small_stamp['revision']==head and small_stamp['driver']==digest(HERE/'tables-preview.mjs')
        assert not any(small_stamp[k] for k in ('completeSite','uploaded','deployable'))
        assert all(digest(partial/kind/file)==v for file,v in small_stamp['hashes'].items())
        shots.extend([check_ui(partial,kind,'partial',limited),check_ui(work,kind,'full',receipt)])
        rebuilt=postings[kind]
        assert rebuilt['pages']==556 and rebuilt['unchanged']==553
        assert rebuilt['delta']==sorted(t.split('#')[0].split('/zh-cn/')[1] for t in index['added'])
        fields=index[kind]
        assert all(fields[k]==read(old)['pages'][k] for k in ['pages','urls','math','display','tex'])
        assert fields['sections']==read(old)['pages']['sections']+3
        assert fields['index']==search['indexes'][i]['asset']
        internal.DIST=work/kind
        links=internal.check()
        links['build']=head
        assert not links['mismatches'] and not links['unresolved_body_targets'],str(links)[:1300]
        assert links['page_count']==556 and not links['sources_empty']
        refs=scan.links(work,kind,catalog)
        external.append(Counter((url,f,p) for url,uses in refs.items() if not scan.own(url) for p,f in uses))
        release={u:{slug[p] for p,_ in uses} for u,uses in refs.items() if u.startswith(prefix)}
        assert release==(target_links if i else {})
        own=review.own_objects({u:v for u,v in refs.items() if scan.own(u) and not u.startswith(prefix)},head,by_id)
        panels=review.panels(internal.DIST,by_id)
        assert panels['panels']==549 and panels['entries']==sum(len(p.get('sources',[])) for p in catalog)
        out[kind]=dict(local_build={k:v for k,v in stamp.items() if k!='virtual'},static_links=links,
                       external_placements=external[-1].total(),external_addresses=len({url for url,f,p in external[-1]}),
                       git=own,panels=panels,local_archives=downloads['archives'],release_links=len(release))
    assert external[0]==external[1]
    # Compare the other 36 screens to the twelve small normal renders. Keep every difference.
    from PIL import Image,ImageChops
    variations=[]
    exact=0
    paths=[(partial,'normal'),(work,'normal'),(partial,'pages'),(work,'pages')]
    for group,(folder,kind) in enumerate(paths[1:],1):
        for (key,left),(alias,right) in zip(shots[0],shots[group],strict=True):
            assert key==alias
            if left==right:
                exact+=1
                continue
            with Image.open(partial/('normal'+key)) as a, Image.open(folder/(kind+key)) as b:
                assert a.size==b.size and a.mode==b.mode=='RGB'
                delta=ImageChops.difference(a,b)
                pixels=[[i%a.width,i//a.width,*rgb] for i,rgb in enumerate(delta.getdata()) if any(rgb)]
                # Reviewed upper-right corner of the second bar only. No global pixel threshold.
                assert key.startswith('-1280-22-')
                expected=([[574,391,1,0,0],[575,392,1,0,0]] if key.endswith('-separate.png')
                          else [[572,390,3,3,3]])
                assert pixels==expected
                variations.append(dict(mode=kind,subset=folder==partial,file=kind+key,pixels=pixels))
    assert exact+len(variations)==36
    out['visual']=dict(sets=len(shots),each=len(shots[0]),checked_states=4*2*2*4,
                       exact=exact,variations=variations)
    before=Counter((url,f,p) for url,uses in scan.links(prior,'normal',catalog).items()
                   if not scan.own(url) for p,f in uses)
    added=list((external[0]-before).elements())
    assert not before-external[0] and len(added)==9 and len({u for u,_,_ in added})==8
    assert Counter(row[2] for row in added)=={'course-lora-low-rank-updates':4,'course-token-embeddings':3,
                                              'course-training-stability':2}
    out['added_external_placements']=sorted(added)
    for field in ['static_links','panels','git']:
        assert out['normal'][field]==out['pages'][field],field
    log=work/'test.log'
    out['test']={k:int(v) for k,v in re.findall(r'^# (tests|pass|fail|cancelled|skipped|todo) (\d+)\s*$',log.read_text('utf8'),re.M)}
    assert out['test']=={'tests':696,'pass':696,'fail':0,'skipped':0,'cancelled':0,'todo':0}
    out['test_log']=digest(log)
    out['measurements']=[]
    for kind in ('normal','pages'):
        m=read(work/(kind+'-build-measure.json'))
        assert m['mode']==kind and m['commit']==head and m['code']==0 and m['receipt']==build[kind]
        assert m['logsha']==digest(work/f'build-{kind}.log') and m['trace']==digest(work/(kind+'-samples.jsonl'))
        raw=[json.loads(line) for line in (work/(kind+'-samples.jsonl')).read_text('utf8').splitlines()]
        assert m['samples']==len(raw) and m['processTreePrivateBytes']==max(r[1]+r[3] for r in raw)
        assert m['minCommitFree']==min(r[4] for r in raw)
        out['measurements'].append(m)
    out['inputs']={p.name:digest(p) for p in sources}
    return out


if __name__=='__main__':
    if len(sys.argv)==4:
        result=compare(*(Path(p).resolve(strict=True) for p in sys.argv[1:]))
        write(report('checked'),result)
        print(result['normal']['static_links'],result['normal']['panels'],result['test'])
    else:
        assert sys.argv[4] in ('files','transport')
        preview.run()
