"""Link the independent trial, private evidence and release rehearsal without emitting source paths or private data."""
from pathlib import Path
from importlib import import_module
import sys

from part17_reader_zip import HERE, ROOT, digest, read, write

trial=import_module('history-projection-20261226')
SELF=Path(__file__).resolve()
STEM=SELF.name.removesuffix('-report.py')


def cross_checks(work):
    root=work/'reader'
    links=read(work/'checked-links.json')
    assert digest(work/'reader-versions.json')==links['version_table']
    assert digest(work/'citation-map.json')==links['references']
    rows=read(work/'reader-versions.json')['items']
    mentions=read(work/'citation-map.json')
    selected=read(work/'reader-paths.json')
    checked=set()
    def check(kind,name,hashes):
        oid=selected[name]
        assert trial.identify('blob',(root/name).read_bytes())==oid
        assert sorted(hashes)==mentions[kind][oid]
        checked.add((name,kind))
    found=[]
    for n,stem,path,commands in [
            (144,'144-proof-population','research/proof-population-online-v1/outside-check.json','commands'),
            (145,'145-expert-cache','research/expert-cache-lab-v1/portability-check.json','portable_commands')]:
        summary='docs/public/labs/'+stem+'/execution-summary-v1.json'
        report=read(root/summary)
        h=report['source_record_sha256']
        check('original',summary,[h])
        assert path in rows[h]['files'] and rows[h]['copy']==digest(root/path)
        source=read(root/path)
        assert source['passed'] and h!=rows[h]['copy']
        commands_in_source=source['commands']
        assert len(commands_in_source)==len(report[commands])==10
        for a,b in zip(commands_in_source,report[commands],strict=True):
            assert b=={key:a[key] for key in b}
        if n==144:
            assert report['source_record']==path
            assert report['members_verified']==source['members_verified']==121
            assert report['commands_succeeded']==source['commands_succeeded']==10
        else:
            assert report['same_byte_outputs']==len(source['same_byte_outputs'])==11
            assert report['portable_training_payload_exact']==source['training_payload_exact']
        found.append(dict(lab=n,matched_commands=len(commands_in_source),summary=summary,record=path,
                          original=h,copy=rows[h]['copy']))
    data='docs/.vitepress/theme/data/evidence-asr.json'
    audio=[v['original_sha256'] for v in read(root/data).values()]
    assert len(audio)==2 and all(rows[h]['copy'] is None for h in audio)
    check('omitted',data,audio)
    plan='scripts/pages-downloads.json'
    aliases={r['previousSha256']:r for r in read(root/plan)['history'] if 'previousSha256' in r}
    assert len(aliases)==4
    for h,row in aliases.items():
        assert row['sha256']==rows[h]['copy']==digest(root/'docs/public'/row['path'])
    for file in (plan,'tests/lab-downloads.test.mjs'):
        check('original',file,aliases)
    versions='docs/public/notices/reader-versions.txt'
    hashes=[line.split()[-1] for line in (root/versions).read_text('utf8').splitlines()
            if line.strip().startswith('原包 ') and line.split()[-1] in rows]
    assert len(hashes)==4
    check('original',versions,hashes)
    covered=set()
    for p,oid in selected.items():
        for kind in ('original','omitted'):
            if p.startswith(('docs/','tests/','scripts/')) and oid in mentions[kind]:
                covered.add((p,kind))
    assert checked==covered
    return dict(paths=len(checked),last_run_references=found,asr_source_hashes=len(audio),
                retired_packages=len(aliases),test_pins=len(aliases),notice_pairs=len(hashes))


def search(work,baseline):
    import subprocess
    target,commits=trial.revised(work)
    render=work/'render-final'
    stage,=render.glob('pages-*')
    result=read(render/'result.json')
    assert result['code']==0 and not read(stage/'manifest.json')['uploaded']
    inputs=read(work/'reader-paths.json')
    for name in ['docs/.vitepress/theme/data/catalog.json','docs/.vitepress/search-reuse.mjs',
                 'docs/.vitepress/search-tokenizer.mjs']:
        assert inputs[name]==trial.identify('blob',(ROOT/name).read_bytes())
        assert inputs[name]==trial.identify('blob',(work/'reader'/name).read_bytes())
    spec=dict(source=commits[-1][1],manifest=digest(stage/'manifest.json'),uploaded=False,
              source_sample=digest(work/'reader-paths.json'),more_inputs=digest(work/'render-inputs.json'),
              log=digest(render/'build.log'),**result)
    write(render/'build.json',spec)
    for args in (['compare-rehearsal-search.mjs',baseline,render,baseline/'rehearsal-search.json'],
                 ['catalog-title-check-20261215.mjs',render]):
        subprocess.run(['node',HERE/args[0],*args[1:]],cwd=ROOT,check=True)
    a=read(render/'rehearsal-search.json')
    b=read(render/'catalog-title-check.json')
    assert a['before']==read(baseline/'rehearsal-search.json')['current']
    assert a['current']['manifest']==b['manifest']==spec['manifest']
    assert a['current']['commit']==b['commit']==spec['source']
    assert sum(row['first'] for row in b['totals'].values())==556
    assert not a['changedTargets'] and not a['unrouted'] and a['queries']==758 and a['targets']==92
    assert len(a['carried'])==33
    assert a['current']['documents']==a['before']['documents']
    write(work/'checked-search.json',dict(title_counts=b['totals'],title_entry=b['entry'],
             reports=[digest(render/f) for f in ('catalog-title-check.json','rehearsal-search.json')],
             before=a['before'],current=a['current'],queries=a['queries'],targets=a['targets'],
             changed=a['changedTargets'],unrouted=a['unrouted'],deltas=a['deltas'],carried=len(a['carried'])))


def markup(work,baseline):
    import re
    from collections import Counter
    old=import_module('evidence-slots-site-20261215')
    earlier,_=old.stage(baseline)
    a=earlier/'pages'
    b=next((work/'render-final').glob('pages-*'))/'pages'
    names=sorted(p.relative_to(a).as_posix() for p in (a/'zh-cn').rglob('*.html'))
    assert len(names)==556
    scope=re.compile(rb'(?<= )data-v-[0-9a-f]{8}(?=[ />])')
    pairs={}
    where=Counter()
    differs=[]
    left=[]
    count=0
    for name in names:
        before,after=old.main_body(a/name),old.main_body(b/name)
        if before!=after:
            differs.append(name)
        for x,y in zip(scope.findall(before),scope.findall(after),strict=True):
            assert pairs.setdefault(x,y)==y
            if x!=y:
                where[x.decode()]+=1
                count+=1
        if scope.sub(lambda m:pairs[m.group()],before)!=after:
            left.append(name)
    assert len(pairs)==len(set(pairs.values()))
    assert differs==read(work/'checked-site.json')['main_changes']
    lesson='zh-cn/course/16-multimodal/flow-matching.html'
    assert left==[lesson],left[:6]
    record='labs/111-flow-matching/results/reader-interface-v1/report.json'
    links=read(work/'checked-links.json')
    assert links['version_table']==digest(work/'reader-versions.json')
    versions=read(work/'reader-versions.json')['items']
    primary,=(h for h,r in versions.items() if record in r['files'])
    copy=versions[primary]['copy']
    assert primary==digest(ROOT/record) and copy==digest(work/'reader'/record)
    normalized=scope.sub(lambda m:pairs[m.group()],old.main_body(a/lesson))
    assert normalized.count(primary.encode())==6
    assert normalized.replace(primary.encode(),copy.encode())==old.main_body(b/lesson)
    linked=dict(lesson=lesson,record=record,original=primary,copy=copy,occurrences=6)
    swaps={x.decode():y.decode() for x,y in pairs.items() if x!=y}
    print('Scopes:',len(swaps),len(pairs),count,'remaining differences',len(left),left[:6])
    def css(root):
        paths=sorted((root/'assets').rglob('*.css'))
        return [p.read_bytes() for p in paths]
    ca,cb=css(a),css(b)
    rb=b'\n'.join(ca)
    rc=b'\n'.join(cb)
    changed_styles=[(x.decode(),rb.count(x),rc.count(y)) for x,y in pairs.items() if x!=y]
    print('Styles',len(ca),len(cb),changed_styles[:10])
    assert len(ca)==len(cb)==1
    tokens=re.compile(rb'data-v-[a-f0-9]{8}')
    assert tokens.sub(b'ID',rb)==tokens.sub(b'ID',rc)
    targets={}
    for x,y in zip(tokens.findall(rb),tokens.findall(rc),strict=True):
        targets.setdefault(x,Counter())[y]+=1
    split={x.decode():{k.decode():n for k,n in group.items()} for x,group in targets.items() if len(group)>1}
    assert set(split)=={'data-v-8d50c081','data-v-d81de50c'}
    legacy=ROOT/'docs/.vitepress/theme/upstream.css'
    assert all(legacy.read_bytes().count(h.encode())==counts[h] for h,counts in split.items())
    result=dict(pages=len(names),raw_differences=len(differs),after_scope_mapping=left,
                remaining_after_record_check=0,linked=linked,all_scope_ids=len(pairs),
                scope_map=swaps,instances=count,css_evidence=changed_styles,css_instances=len(tokens.findall(rb)),
                split_css_ids=split,css_matches_except_scope_ids=True)
    write(work/'checked-markup.json',result)


def nav(work,baseline,cli):
    import json
    old=import_module('evidence-slots-site-20261215')
    earlier,_=old.stage(baseline)
    final,=(work/'render-final').glob('pages-*')
    source=HERE/(STEM+'-nav.js')
    results=[]
    for name,stage in (('old',earlier),('new',final)):
        folder=work/('nav-'+name)
        folder.mkdir(exist_ok=True)
        cfg=dict(base=f'http://127.0.0.1:{old.http.PORT}/llm-from-zero/',out=folder.as_posix(),
                 pages=['zh-cn/labs/audio-frame-ledger','zh-cn/course/16-multimodal/flow-matching','zh-cn/models/microsoft-phi'])
        js=folder/'check.js'
        js.write_text(source.read_text('utf8').replace('__CONFIG__',json.dumps(cfg)),'utf8')
        with old.http.serve(folder,stage/'pages'):
            result=old.http.cli_run.exercise(str(cli),js)
        assert not result['errors'],result['errors'][:4]
        assert len(result['results'])==6
        for r in result['results']:
            r['png']=digest(folder/r['shot'])
        results.append(result['results'])
        write(folder/'observations.json',result)
    comparisons=[]
    for prev,after in zip(*results,strict=True):
        diff=[k for k in prev if prev[k]!=after[k]]
        comparisons.append(dict(original=prev,changes={k:after[k] for k in diff}))
        print(prev['width'],prev['path'],prev['shown'],diff)
    write(work/'checked-nav.json',dict(probe=digest(source),comparisons=comparisons))


def complete(work):
    target,pairs=trial.revised(work)
    primary=read(HERE/(STEM+'.json'))
    assert primary['source']==trial.PIN and primary['graph']['tip']==pairs[-1][1]
    assert primary['links']==read(work/'checked-links.json')
    for name,h in primary['tools'].items():
        assert digest(HERE/name)==h
    files={key:read(work/('checked-'+key+'.json'))
           for key in ('reader','site','markup','browser','search','nav','checkout','long-paths')}
    reader,site,markup=files['reader'],files['site'],files['markup']
    assert reader['sample']['tip']==pairs[-1][1]
    assert reader['isolated']['metrics']==reader['primary']['metrics']
    assert reader['isolated']['metrics']['pass']==720 and reader['publishing']['tests']==19
    assert reader['sample']['files']+site['render_inputs']['added']==site['total_inputs']
    assert site['articles']==markup['pages']==556
    differences=site.pop('main_changes')
    assert len(differences)==markup['raw_differences'] and not markup['remaining_after_record_check']
    assert markup['css_matches_except_scope_ids'] and markup['linked']['occurrences']==6
    assert not files['browser']['errors'] and files['browser']['manifest']==site['manifest']
    assert len(files['browser']['visits'])==2
    for visit in files['browser']['visits']:
        assert len(visit['layouts'])==2
        for layout in visit['layouts']:
            assert layout['same_png'] and layout['sha256']==digest(work/'render-final'/layout['shot'])
    search=files['search']
    assert search['current']['manifest']==site['manifest'] and search['before']['manifest']==site['before']
    assert search['current']['commit']==pairs[-1][1] and search['before']['documents']==search['current']['documents']
    assert not search['deltas'] and not search['changed'] and not search['unrouted']
    assert len(files['nav']['comparisons'])==6 and digest(HERE/(STEM+'-nav.js'))==files['nav']['probe']
    for view in files['nav']['comparisons']:
        assert not view['changes']
        s=view['original']
        for source in ['nav-old','nav-new']:
            assert digest(work/source/s['shot'])==s['png']
    package=read(work/'package/receipt.json')
    sent=read(work/'transport.json')
    assert package['commit']==pairs[-1][1] and package['rehearsal'] and not package['uploaded']
    assert package['manifest_sha256']==site['manifest']
    assert sent['prepared']==package and sent['read_back']==package['tree_deployed'] and not sent['uploaded']
    assert sent['local_http_responses']==30 and sent['tests']==19
    assert package['gzip_sha256']==digest(work/'package'/package['package'])
    assert files['checkout']['tip']==pairs[-1][1] and files['long-paths']['after']==0
    assert files['checkout']['loaded']+files['checkout']['skipped']==primary['graph']['candidate_files']
    assert git_tip(target)==pairs[-1][1]
    sources=[SELF,HERE/(STEM+'-reader.py'),HERE/(STEM+'-nav.js'),HERE/(STEM+'-ship.py'),
             HERE/'sample-boundary-20261226.js',HERE/'compare-rehearsal-search.mjs',
             HERE/'catalog-title-check-20261215.mjs',HERE/'source-test-inputs-20261214.cjs']
    summary=dict(pin=trial.PIN,projection=digest(HERE/(STEM+'.json')),tip=pairs[-1][1],
                 scripts={p.name:digest(p) for p in sources},selected_references=cross_checks(work),
                 checks=files,check_files={k:digest(work/('checked-'+k+'.json')) for k in files},
                 transport={k:sent[k] for k in ('tests','local_http_responses','transferred','read_back','lint')},
                 transport_receipt=digest(work/'transport.json'),package_digest=package['gzip_sha256'],
                 uploaded=False,public_release=False)
    write(SELF.with_suffix('.json'),summary)
    print('Recorded',summary['tip'],site['total_inputs'],summary['transport']['read_back'])


def git_tip(repo):
    return trial.git(repo,'rev-parse',trial.REF).decode().strip()


if __name__=='__main__':
    if not __debug__ or len(sys.argv)<3:
        raise SystemExit('search|markup WORK PREVIOUS, nav WORK PREVIOUS CLI or complete WORK')
    commands={f.__name__:f for f in (search,markup,nav,complete)}
    commands[sys.argv[1]](*(Path(p).resolve(strict=True) for p in sys.argv[2:]))
