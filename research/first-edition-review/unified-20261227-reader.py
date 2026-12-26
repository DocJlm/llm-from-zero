"""Audit the isolated build against Git input, prior author preview and reader behavior."""
from collections import Counter
from hashlib import sha256
from importlib import import_module
from io import BytesIO
from pathlib import Path
from urllib.parse import quote
from urllib.request import build_opener,ProxyHandler
from zipfile import ZipFile
import json
import subprocess
import sys

from part17_reader_zip import HERE,ROOT,digest,read,write

SELF=Path(__file__).resolve()
build=import_module('unified-20261227-project')
builder=import_module('unified-20261227-build')
first=import_module('reverse-records-20261227-site')
old='edition-rebuild-20261226'
short='reverse-records-20261227'
audio=import_module('tool-queues-20261226-recordings')
lab=import_module('lab-directory-20261226')
survey=import_module('reader-link-review')
prior=read(HERE/'reverse-records-20261227-site.json')
qa=lab.qa
http=qa.page_check.http


def locate(work):
    site,=work.glob('pages-*')
    data=read(work/'build.json')
    assert data['driver']==digest(Path(build.__file__)) and data['private']==build.PIN
    assert data['builder']==digest(Path(builder.__file__))
    assert data['owner']==digest(Path(build.stage.__file__))
    assert data['manifest']==digest(site/'manifest.json')
    proof=data['transport']['prepared']
    assert proof==read(work/'package/receipt.json') and proof['rehearsal'] and not proof['uploaded']
    assert data['source']==proof['commit']==data['projection']['source']
    assert not data['uploaded'] and not data['transport']['uploaded']
    return site,data,proof


def graph(work):
    site,data,proof=locate(work)
    root=site/'pages'
    # Compare the private source and candidate at the paths recorded by publishing/prepare.py.
    author={k:build.git(ROOT,'rev-parse',build.PIN+':'+k).decode().strip() for k in proof['git_objects']}
    differences=sorted(k for k,v in author.items() if v!=proof['git_objects'][k])
    assert differences==['docs','labs','scripts'],differences
    reader,header=build.locate(work)
    files=build.step.files(reader,data['source'])
    check=build.compare(reader,files,data['source'])
    assert check==data['difference']
    unchanged=build.git(ROOT,'diff','--name-only',prior['build']['source'],build.PIN,'--',
                         'docs','labs','scripts','tests','publishing','.github','package-lock.json','package.json','preview.config.mjs')
    # Git names a changed teaching component. The previous receipt still applies to the script and the template.
    component='docs/.vitepress/theme/components/ReverseRecords.vue'
    assert unchanged.decode().splitlines()==[component]
    original=build.git(ROOT,'show',prior['build']['source']+':'+component)
    now=(reader/component).read_bytes()
    assert now==build.git(ROOT,'show',build.PIN+':'+component)
    assert now.split(b'<style')[0]==original.split(b'<style')[0]
    assert digest(reader/component)==read(HERE/(short+'-touch.json'))['component']
    assert digest(reader/'docs/.vitepress/zip-sizes.json')==digest(ROOT/'docs/.vitepress/zip-sizes.json')
    # Independent static rendering and local search use the same text for both inputs.
    for k in files:
        if k.startswith('docs/') and k.endswith(('.md','.vue','.mjs')):
            assert build.trial.identify('blob',(ROOT/k).read_bytes())==files[k][1],k
    names={p.relative_to(root).with_suffix('').as_posix() for p in (root/'zh-cn').rglob('*.html')}
    assert len(names)==560
    links=qa.prior.check_links(root,names)
    nav=qa.walk_site(root)
    items={p['id']:p for p in lab.catalog}
    assert len(items)==560
    panels=survey.panels(root,items)
    assert (nav,links,panels)==tuple(prior['graph'][k] for k in ('nav','links','panels'))
    main=qa.page_check.main_body(root/'zh-cn/labs/index.html').decode('utf8')
    assert all('/llm-from-zero'+r['link'] in lab.urls(main) for r in lab.expected())
    for page,marks in first.targets.items():
        article=(root/'zh-cn'/(page+'.html')).read_text('utf8')
        assert all(article.count('id="'+k+'"')==1 for k in marks)
    dirs,archive=lab.archives(site)
    assert len(dirs)==len(archive)==200
    sizes=read(ROOT/'docs/.vitepress/zip-sizes.json')
    moved={s['url'] for s in read(site/'manifest.json')['release']}
    assert moved<=archive.keys() and len(moved)==29
    locations=Counter()
    labels=set()
    for slug in names:
        f=root/(slug+'.html')
        text=f.read_text('utf8')
        assert 'katex-error' not in text
        zips=[url for url in lab.urls(text) if url in archive]
        labels.update(zips)
        assert len(zips)==text.count('class="zip-space"'),slug
        if zips: locations['pages']+=1
        for url in zips:
            locations['external' if url in moved else 'site']+=1
    assert labels==set(archive) and locations['external']+locations['site']>0
    assert len(sizes)==200
    for url,(file,h) in archive.items():
        with ZipFile(file) as z:
            members=[i for i in z.infolist() if not i.is_dir()]
            assert sizes[h]==dict(download=file.stat().st_size,unpacked=sum(i.file_size for i in members),files=len(members))
    result=dict(manifest=data['manifest'],privatePreview=digest(HERE/(short+'-site.json')),
                treesCompared=len(author),different=differences,checked=check,sourceChange=component,templateSame=True,
                links=links,nav=nav,panels=panels,labs=len(lab.expected()),archives=len(archive),locations=locations)
    print(differences,links,locations,flush=True)
    write(work/'graph.json',result)


def recordings(work,voice):
    site,data,receipt=locate(work)
    controls,refs=audio.sources(voice)
    pcm=[clip for raw,clip in controls.values()]
    def matches(raw):
        return sha256(raw).hexdigest() in controls,any(p in raw for p in pcm)
    for raw,clip in controls.values():
        assert matches(raw)==(True,True)
        assert matches(b'prefix'+clip+b'suffix')==(False,True)
    counts=Counter()
    extensions=Counter()
    depth_count=Counter()
    def visit(name,raw,depth):
        assert depth<10
        suffix=Path(name).suffix.lower()
        depth_count[depth]+=1
        counts['members' if depth else 'files']+=1
        counts['member_bytes' if depth else 'outer_bytes']+=len(raw)
        by_file,by_wave=matches(raw)
        assert not by_file and not by_wave,(name,by_file,by_wave)
        if suffix in ['.wav','.mp3','.m4a','.ogg','.opus','.aac','.aif','.flac']:
            extensions[suffix]+=1
        if suffix=='.zip' or raw.startswith((b'PK\x03\x04',b'PK\x05\x06')):
            counts['nested' if depth else 'archives']+=1
            with ZipFile(BytesIO(raw)) as z:
                for item in z.infolist():
                    if not item.is_dir():
                        assert item.file_size<256*1024**2
                        visit(item.filename,z.read(item),depth+1)
    for kind in ['pages','release']:
        total=size=0
        for p in (site/kind).rglob('*'):
            if p.is_file():
                raw=p.read_bytes()
                visit(p.name,raw,0)
                total+=1
                size+=len(raw)
        part=receipt['trees'][kind]
        assert (total,size)==(part['files'],part['bytes'])
    assert counts['archives']==receipt['site']['local']+receipt['site']['remote']==200
    assert counts['members']>=129762
    result=dict(source=data['source'],manifest=data['manifest'],program=digest(Path(audio.__file__)),inputs=refs,
                controls=dict(files=len(controls),wrapped_pcm=len(pcm),repeated_files=6),
                counts=dict(counts),depth=dict(depth_count),extensions=dict(extensions),
                matches=dict(file_hash=0,complete_pcm=0),played=False,uploaded=False)
    write(work/'recordings.json',result)
    print(counts,flush=True)


def routes(work):
    site,data,receipt=locate(work)
    direct=build_opener(ProxyHandler({}))
    with http.serve(work,site/'pages'):
        out=subprocess.check_output([sys.executable,'-B','-X','utf8','publishing/check_site.py',
              str(work/'package'),'--local-port',str(http.PORT)],cwd=ROOT)
        report=json.loads(out)
        assert not report['online'] and report['transport']==receipt['gzip_sha256']
        assert report['checker']==digest(ROOT/'publishing/check_site.py')
        excluded={r['path'] for r in read(site/'manifest.json')['release']}
        seen=[]
        for line in (site/'pages/labs/archive-checksums.txt').read_text('utf8').splitlines():
            h,name=line.split('  ',1)
            if name in excluded:
                continue
            url=report['origin']+'/llm-from-zero/'+quote(name,safe='/')
            with direct.open(url,timeout=50) as response:
                assert response.status==200 and response.geturl()==url
                checksum=sha256()
                total=0
                while block:=response.read(1<<20):
                    checksum.update(block)
                    total+=len(block)
            assert checksum.hexdigest()==h and total==(site/'pages'/name).stat().st_size
            seen.append([name,h,total])
    assert len(seen)==len({r[0] for r in seen})==171
    result=dict(manifest=data['manifest'],status=report,archives=len(seen),bytes=sum(r[2] for r in seen),
                inventory=sha256(json.dumps(sorted(seen)).encode()).hexdigest())
    write(work/'routes.json',result)
    print(result,flush=True)


def search(work):
    site,record,receipt=locate(work)
    for script in ('tool-queues-20261226-titles.mjs','tool-queues-20261226.mjs','lab-directory-20261226.mjs',short+'-site.mjs'):
        subprocess.run(['node',HERE/script,work],cwd=ROOT,check=True)
    titles,rebuilt,queries=[read(work/(k+'.json')) for k in ('catalog-title-check','rebuilt-search','checked-queries')]
    assert not titles['exceptions'] and titles['pages']==rebuilt['pages']==560
    assert titles['entry']==rebuilt['entry']==queries['info']['index']
    assert queries['first']==queries['targets']==92 and len(queries['empty'])==3
    assert all(v['manifest']==record['manifest'] for v in (titles,rebuilt,queries['info']))
    assert not queries['changed'],queries['changed']
    sections=read(work/'sections.json')
    assert sections['script']==digest(HERE/(short+'-site.mjs')) and sections['index']==titles['entry']
    assert sections['manifest']==record['manifest'] and sections['rows']==prior['search']['sections']['rows']
    # The previous temporary stage did not retain its raw numeric sequence. Record all changes.
    old=prior['search']['rebuilt']
    differences={k:[old[k],rebuilt[k]] for k in ('bytes','rawBytes','sourceSHA256','parts','entry')
                 if old[k]!=rebuilt[k]}
    for k in ['terms','documents','pages']:
        assert rebuilt[k]==old[k],k
    assert queries['ranks']==prior['search']['queries']['ranks']
    # Compare every posting to the actual author text, and require the exact serialized
    # hash when using the candidate's section order, in addition to query regression.
    evidence=read(work/'semantic.json')
    assert evidence['manifest']==record['manifest'] and evidence['source']==record['source']
    assert evidence['program']==digest(HERE/'edition-rebuild-20261226-index.mjs')
    for k in ['serial','aligned','received']:
        assert evidence[k]['canonical']==evidence['received']['canonical']
    for k in ['aligned','received']:
        assert evidence[k]['sha256']==rebuilt['sourceSHA256'] and evidence[k]['parts']==rebuilt['parts']
        assert evidence[k]['terms']==rebuilt['terms'] and evidence[k]['rawBytes']==rebuilt['rawBytes']
    assert evidence['sections']==rebuilt['documents'] and evidence['pages']==rebuilt['pages']
    assert max(evidence['averageDifferences'])<1e-9
    write(work/'search.json',dict(manifest=record['manifest'],titles=titles,rebuilt=rebuilt,queries=queries,
          equivalentContent=evidence,sections=sections,changesFromPrior=differences,byteIdenticalToPrior=not differences))


def browser(work,cli):
    site,record,receipt=locate(work)
    programs={
        'reading':HERE/(old+'-reader.js'),
        'keyboard':HERE/(short+'-site.js'),
        'touch':HERE/(short+'-touch.js')
    }
    base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/zh-cn/'
    code=first.labnotes
    config=dict(base=base,folder=work.as_posix(),url=base+next(iter(first.targets))+'#read-backwards',
                targets=first.targets,cases=read(first.proof)['basic'],
                examples=[code.source(code.BASIC,'range(len(records) - 1, -1, -1)').strip(),
                          code.source(code.ADV,'range(reward.shape[1] - 1, -1, -1)').strip()])
    results={}
    with http.serve(work,site/'pages'):
        for key,program in programs.items():
            target=work/(key+'.js')
            source=program.read_text('utf8')
            marker='__CONFIG__' if key=='touch' else '__CFG__'
            assert source.count(marker)==1
            target.write_text(source.replace(marker,json.dumps(config)),'utf8')
            print('browser',key,flush=True)
            output=http.cli_run.exercise(str(cli),target)
            assert not output['errors'],output['errors'][:3]
            assert len(output['pictures'])==(2 if key=='touch' else 8)
            for pic in output['pictures']:
                pic['sha256']=digest(work/pic['file'])
            if key!='touch':
                assert [r['width'] for r in output['visits']]==[320,390,768,1280]
            results[key]=dict(program=digest(program),**output)
            write(work/(key+'-visits.json'),results[key])
    for row in results['keyboard']['visits']:
        assert row['states']==47 and row['cases']==12 and row['reset'] and row['snippets']==2
        assert row['maxOverflow']<=1
    rows=results['touch']['results']
    cases=read(first.proof)['basic']
    previous=read(HERE/(short+'-touch.json'))
    assert len(rows)==len(previous['results'])==14
    assert {(r['width'],r['size'],r['sample']) for r in rows}=={
        (w,s,n) for w,s in [(320,22),(320,17),(340,22),(360,22),(390,17),(390,22),(768,22)] for n in (0,1)}
    for r,prior_case in zip(rows,previous['results'],strict=True):
        assert all(r[k]==prior_case[k] for k in ('width','height','size','sample'))
        readings=r['readings']
        assert len(readings)==5 and r['overflow']<=1
        assert all(x['inside'] and x['h']>=43.9 for x in readings)
        assert max(abs(x['top']-readings[0]['top']) for x in readings)<=1,r
        totals=[0]+[d[-1] for d in cases[r['sample']*3]['printed']]
        assert [x['record'] for x in readings]==[[f'{i} / 4',str(t)] for i,t in enumerate(totals)]
    images=[pic['file'] for result in results.values() for pic in result['pictures']]
    assert len(images)==len(set(images))==18
    write(work/'browser.json',dict(manifest=record['manifest'],results=results,controls=digest(first.proof)))
    print('reading, keyboard and fixed taps',len(rows),flush=True)


def finish(work):
    site,record,proof=locate(work)
    result=dict(source=record['source'],manifest=record['manifest'],build=record,program=digest(SELF),uploaded=False)
    for name in ('graph','search','recordings','routes','browser','literals'):
        row=read(work/(name+'.json'))
        assert row['manifest']==record['manifest']
        result[name]=row
    mapped=read(work/'lab-links.json')
    assert mapped['source']==record['source'] and mapped['manifest']==record['manifest']
    assert mapped['program']==digest(HERE/'unified-20261227-labs.py')
    assert mapped['withSource']==203 and len(mapped['manual'])==8
    assert mapped['assignments']==2094 and mapped['archiveCount']==200
    result['labRoutes']=mapped
    packing=read(work/'last-pack.json')
    assert packing['source']==record['source'] and packing['private']==record['private']
    assert packing['program']==digest(HERE/'unified-20261227-tail.py')
    assert sum(packing['added'].values())+packing['extra']['repeated']==packing['extra']['records']
    assert not packing['uploaded'] and not packing['repackedEarlier']
    result['increment']=packing
    scan=result['literals']
    assert scan['program']==digest(HERE/(old+'-literals.py')) and not scan['uploaded']
    assert not (set(scan['matches'])-{'projectOrStage'})
    for this,other in [('outer','files'),('outerBytes','outer_bytes'),('members','members'),('memberBytes','member_bytes'),
                       ('zip','archives'),('nested','nested')]:
        assert scan['counts'][this]==result['recordings']['counts'][other]
    assert result['search']['equivalentContent']['program']==digest(HERE/(old+'-index.mjs'))
    for name,row in record['actions'].items():
        assert digest(work/(name+'.log'))==row['log']
    for key,path in [('reading',old+'-reader.js'),('keyboard',short+'-site.js'),('touch',short+'-touch.js')]:
        out=result['browser']['results'][key]
        assert out['program']==digest(HERE/path)
        for pic in out['pictures']:assert digest(work/pic['file'])==pic['sha256']
    assert build.b.stream_digest(work/'package'/proof['package'])==proof['gzip_sha256']
    assert record['transport']==read(work/'package/transport.json')
    trial=read(work/'initial.json')
    assert trial['source']==record['source'] and trial['manifest']==record['manifest']
    assert trial['script']==digest(HERE/'unified-20261227-first.py') and trial['temporaryReleased']
    assert len(trial['calls'])==5 and sum(i.get('tests',0) for i in trial['calls'])==20
    result['intro']=trial
    shots={}
    for key,ref in [('reading',old+'.json'),('keyboard',short+'-site.json'),('touch',short+'-touch.json')]:
        old_result=read(HERE/ref)
        before=old_result if key=='touch' else old_result['browser']
        observed=result['browser']['results'][key]
        assert before.get('program',before.get('browser'))==observed['program']
        old_set={r['file']:r['sha256'] for r in before['pictures']}
        new_set={r['file']:r['sha256'] for r in observed['pictures']}
        assert set(old_set)==set(new_set)
        different=sorted(k for k in new_set if new_set[k]!=old_set[k])
        assert different==(['mid-320.png','miss-320.png'] if key=='keyboard' else [])
        shots[key]=dict(previous=ref,proof=digest(HERE/ref),total=len(new_set),different=different)
    result['screens']=shots
    earlier=HERE/'relocation-20261226.json'
    explanation=read(earlier)
    assert scan['review']==read(HERE/'edition-rebuild-20261226.json')['literals']['review']
    assert scan['review']['recordsDigest']==explanation['recordsDigest']
    originals=explanation['filesByKey']
    for key,row in originals.items():
        assert row['bytes']==(site/key).stat().st_size and row['sha256']==digest(site/key)
    items={(row['path'],row['sha256']) for k,row in originals.items() if k.endswith('.zip')}
    copy,header=build.locate(work)
    helpfile=copy/'docs/.vitepress/recorded-paths.json'
    assert {(i['path'],i['hash']) for i in read(helpfile)}==items
    assert len(originals)==37 and len(read(helpfile))==len(items)==24
    result['recordedPaths']=dict(inventory=digest(earlier),hints=digest(helpfile),files=len(originals),
                                 archived=len(items),unchanged=True,historicalPathsPresent=True)
    result['publicApproval']=False
    write(work/'checked.json',result)
    (work/'checked.json').replace(work/'verified.json')


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    paths=[Path(x).resolve(strict=True) for x in sys.argv[2:]]
    {'browser':browser,'graph':graph,'search':search,'finish':finish,
     'routes':routes,'recordings':recordings}[sys.argv[1]](*paths)
