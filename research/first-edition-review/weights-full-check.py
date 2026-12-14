"""Verify actual joined production renders and the two full indexes at one source commit."""
from collections import Counter
from importlib import import_module
from pathlib import Path
import re
import json
import sys
import subprocess

from part17_reader_zip import HERE,ROOT,digest,read,write

preview = import_module("weights-full")
scan = import_module("reader-link-http")
review = import_module("reader-link-review")
internal = import_module("production-links-20261209")
name = preview.NAME
head = preview.HEAD


def report(suffix):
    return HERE/(name+'-'+suffix+'.json')


def compare(work):
    assert __debug__
    sources = [report(n) for n in ['index','search','search-cases','expected','downloads','pages-downloads',
                                    'assets-normal','assets-pages','browser-normal','browser-pages','postings']]
    index, search, plan, expected, full, small, a, b, normal, staged, postings = map(read,sources)
    build = index['localPreview']
    assert build['commit']==head and not build['uploaded'] and not build['deployable']
    assert build==search['localPreview'] and index['commit']==search['commit']==head
    assert build['driver']==digest(HERE/'local-book-preview.mjs')
    assert index['driver']==digest(HERE/'local-preview-index.mjs')
    assert index['expected']==dict(key=name+'-expected',fields=expected['expected'],sha256=digest(report('expected')))
    assert len(index['added'])==7 and postings['commit']==head
    assert postings['driver']==digest(HERE/'weights-postings.mjs')
    assert all(digest(HERE/(key+'.json'))==sha for key,sha in postings['inputs'].items())
    assert len(expected['changed'])==7 and expected['tests']==687
    assert search['checker']==digest(HERE/'local-preview-search.mjs')
    assert search['plan']==digest(report('search-cases')) and search['baseline']==digest(HERE/plan['baseline'])
    assert search['total']==search['identicalHitSets']==search['first16Identical']==751
    assert not search['tiedOrderChanges'] and len(search['targets'])==len(plan['targets'])==85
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
    for i,(kind,downloads,assets,ui) in enumerate([('normal',full,a,normal),('pages',small,b,staged)]):
        receipt=work/(kind+'-preview.json')
        stamp=read(receipt)
        assert stamp['kind']==kind and not stamp['deployable'] and not stamp['uploaded']
        assert stamp['driver']==build['driver'] and stamp['commit']==head
        assert all(check['stamp']==build[kind]==digest(receipt) and check['commit']==head
                   and check['local_only'] for check in [downloads,assets,ui])
        assert not downloads['missing'] and downloads['driver']==digest(HERE/'local-preview-downloads.py')
        assert assets['kind']==kind and assets['driver']==digest(HERE/'local-preview-assets.py')
        assert assets['checked']==len(stamp['virtual']) and assets['excluded_head_404']==49*i
        assert assets['port']==downloads['port']
        assert ui['kind']==kind and ui['driver']==digest(HERE/'weights-full.py') and ui['script']==digest(HERE/'joined-book.js')
        assert ui['local_driver']==digest(HERE/'joined-book.py')
        controls=ui['controls']
        assert controls['cases']==digest(HERE/'weights-ui.py') and controls['script']==digest(HERE/'weights-ui.js')
        preview.verify_controls(controls['report'])
        for r,shots in zip(controls['report']['results'],expected['shots'],strict=True):
            assert all(digest(work/n)==v for n,v in r['shots'].items())
            assert list(r['shots'].values())==shots
        rebuilt=postings[kind]
        assert rebuilt['verified']==expected['verifiedIndex']
        assert rebuilt['pages']==556 and rebuilt['unchanged']==549
        assert sorted('docs/zh-cn/'+k+'.md' for k in rebuilt['delta'])==expected['changed']
        assert list(rebuilt['sample'].values())==expected['bodies']
        assert not ui['report']['errors'] and ui['report']['partsSeen']>0
        assert [row['width'] for row in ui['report']['runs']]==[320,1280]
        for r in ui['report']['runs']:
            assert len(r['queries'])==7 and len(r['visits'])==7 and abs(r['returned']-85)<7
            assert len(r['screens'])==2 and r['formulas']==33
            assert all(digest(work/n)==v for n,v in r['screens'].items())
            for _,src,dest in preview.ASSETS:
                saved=work/f"{kind}-joined-{r['width']}-{dest}"
                assert digest(saved)==r['downloads'][dest]==digest(preview.PUBLIC/src)
        fields=index[kind]
        assert all(fields[k]==v for k,v in expected['expected'].items())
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
    for field in ['static_links','panels','git']:
        assert out['normal'][field]==out['pages'][field],field
    log=work/'test.log'
    out['test']={k:int(v) for k,v in re.findall(r'^# (tests|pass|fail|cancelled|skipped|todo) (\d+)\s*$',log.read_text('utf8'),re.M)}
    assert out['test']=={'tests':687,'pass':687,'fail':0,'skipped':0,'cancelled':0,'todo':0}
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
    result=compare(Path(sys.argv[1]).resolve(strict=True))
    write(report('checked'),result)
    print(result['normal']['static_links'],result['normal']['panels'],result['test'])
