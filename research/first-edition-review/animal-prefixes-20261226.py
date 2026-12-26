"""Compare production lesson text, local search and keyboard interactions with two measured exercises."""
from importlib import import_module
from pathlib import Path
from hashlib import sha256
import json
import subprocess
import sys
from part17_reader_zip import HERE,ROOT,digest,read,write

prior=import_module('evidence-slots-site-20261215')
SELF=Path(__file__).resolve()
OLD='a3ddeb527ffbfb97f7c742b56e618b651c6d5239'
PRE_FIX='8b29db80327afc8e2ae43c3b1b61c13772305a00'
REV='5413a61bca6dfdffaa3d58d15144f378cb128c52'
PAGES=['zh-cn/course/02-computer-python/python-install-environments','zh-cn/course/05-text-language/tokenizers-and-bpe']
HEADINGS=['three-environment-records','dog-wolf-prefix']
ROUTES=['/llm-from-zero/'+p+'#'+a for p,a in zip(PAGES,HEADINGS,strict=True)]
DATA=ROOT/'docs/.vitepress/theme/data/animal-prefixes.json'
MAN=ROOT/'research/manifests'


def proofs(commit=REV):
    assert commit in (PRE_FIX,REV)
    path='docs/.vitepress/theme/components/AnimalPrefixes.vue'
    component=sha256(subprocess.check_output(['git','show',commit+':'+path],cwd=ROOT)).hexdigest()
    if commit==REV:
        assert component==digest(ROOT/path)
    pins={}
    for key in ('diy-systems-20261226','diy-prefix-pairs-20261226'):
        receipt=MAN/(key+'.json')
        assert read(receipt)['script']==digest(ROOT/'research/reading'/(key+'.py'))
        pins[key]=digest(receipt)
    systems=read(MAN/'diy-systems-20261226.json')
    exports=[s['exported'] for s in systems['revisions'] if 'exported' in s]
    assert [e['pins'] for e in exports]==[82,84,87]
    assert all(x['dry_run']['editable_rejected_in_hash_mode'] for x in exports)
    assert systems['frozen_inputs_probe']['exit']==1
    quiz=read(MAN/'diy-prefix-pairs-20261226.json')
    assert quiz['data']==digest(DATA) and quiz['quiz']['settings']==10201
    assert [a['forward']['unequal_scores'] for a in quiz['rows']]==[0,0,50257]
    pins.update(input=quiz['data'],component=component,
                logic=digest(ROOT/'docs/.vitepress/theme/utils/animal-prefixes.mjs'),
                test=digest(ROOT/'tests/animal-prefixes.test.mjs'))
    return pins


def browser(out,cli):
    stage,build=prior.stage(out)
    assert build['source'] in (PRE_FIX,REV)
    search=read(out/'rehearsal-search.json')
    assert search['current']['manifest']==build['manifest']
    first,second,additional=search['extra']
    for i,r in enumerate([first,second,additional]):
        assert r['top'][0]==ROUTES[min(1,i)],r
    cfg=dict(base=f'http://127.0.0.1:{prior.http.PORT}/llm-from-zero/',out=out.as_posix(),
             rows=read(DATA),first=ROUTES[0],firstQuery=first['query'],second=ROUTES[1],secondQuery=second['query'])
    driver=out/'animal.js'
    driver.write_text(SELF.with_suffix('.js').read_text('utf8').replace('__CONFIG__',json.dumps(cfg)),'utf8')
    with prior.http.serve(out,stage/'pages'):
        result=prior.http.cli_run.exercise(str(cli),driver)
    assert not result['errors'],result['errors'][:5]
    result.update(revision=build['source'],manifest=build['manifest'],proofs=proofs(build['source']),queries=[first['query'],second['query']],
                  script=digest(SELF.with_suffix('.js')),runner=digest(Path(prior.http.cli_run.__file__)))
    for view in result['visits']:
        for row in view['quiz']:
            row['sha256']=digest(out/row['shot'])
    write(out/'animal-ui.json',result)
    print([(row['width'],row['dark'],len(row['quiz'])) for row in result['visits']])


def layout(out):
    return out.with_name('animal-prefixes-20261226')


def matrix(out,cli):
    stage,build=prior.stage(out)
    assert build['source'] in (REV,PRE_FIX)
    source=SELF.with_name(SELF.stem+'-layout.js')
    driver=out/'grid-check.js'
    payload=dict(url=f'http://127.0.0.1:{prior.http.PORT}'+ROUTES[1])
    driver.write_text(source.read_text('utf8').replace('__CONFIG__',json.dumps(payload)),'utf8')
    with prior.http.serve(out,stage/'pages'):
        result=prior.http.cli_run.exercise(str(cli),driver)
    assert not result['errors'],result['errors'][:4]
    screens=result['screens']
    assert len(screens)==60 and len(set(tuple(r[:3]) for r in screens))==60
    problems=[r for r in screens if r[3]!=[1]*4 or max(r[5:])>1]
    result.update(program=digest(source),manifest=build['manifest'],source=build['source'],
                  checked=len(screens),problems=problems,
                  fields=['fontSize','width','mode','metricLineCounts','tokenRows','componentExcess','pageExcess'])
    write(out/'grid-result.json',result)
    print('Grid issues',len(problems),problems[:3],flush=True)
    if build['source']==PRE_FIX:
        assert any(r[:3]==[17,320,2] and max(r[3])>1 for r in problems)
    else:
        assert not problems,problems[:2]
        for _,width,mode,lines,sizes,over,page in screens:
            if width<=760:
                assert sizes==([[4],[4]] if mode==0 else [[4,3],[4,3]])


def coverage(out):
    proof={}
    expected=digest(SELF.with_name(SELF.stem+'-layout.js'))
    for folder,commit,label in [(layout(out),PRE_FIX,'before'),(out,REV,'after')]:
        row=read(folder/'grid-result.json')
        assert row['program']==expected and not row['errors'] and row['source']==commit
        build=read(folder/'build.json')
        assert build['manifest']==row['manifest'] and build['source']==commit and not build['uploaded']
        actual=[r for r in row['screens'] if r[3]!=[1]*4 or max(r[5:])>1]
        assert row['problems']==actual and row['checked']==len(row['screens'])==60
        assert {(a,b,c) for a,b,c,*rest in row['screens']}=={
            (a,b,c) for a in (17,22) for b in (320,360,390,480,760,768,960,1024,1280,1440) for c in range(3)}
        if label=='before':
            assert len(actual)==9 and all(r[5:]==[0,0] for r in actual)
            assert {(r[0],r[1]) for r in actual}=={(17,320),(17,360),(22,390)}
        else:
            assert not actual
            assert all(r[4]==([[4],[4]] if r[2]==0 else [[4,3],[4,3]]) for r in row['screens'] if r[1]<=760)
        sample=read(folder/'animal-ui.json')
        assert sample['revision']==commit and sample['manifest']==row['manifest']
        assert not sample['errors'] and sample['script']==digest(SELF.with_suffix('.js'))
        assert sample['proofs']==proofs(commit)
        measurements=[]
        for entry in sample['visits']:
            for state in entry['quiz']:
                assert state['sha256']==digest(folder/state['shot'])
                measurements.append(dict(width=entry['width'],size=state['size'],height=state['layoutB']['height'],
                                         shot=state['sha256']))
        proof[label]=dict(input=commit,manifest=row['manifest'],cases=len(row['screens']),
                          wraps=actual,report=digest(folder/'grid-result.json'),screens=measurements)
    return dict(program=expected,**proof)


def assignments():
    inventory=import_module('scope-paths-20261214')
    original=read(HERE/'scope-paths-20261214.json')
    assert original['script']==digest(Path(inventory.__file__))
    actual=inventory.evidence()
    prior_classes={k:v['classes'] for k,v in original['fixed']['groups'].items()}
    assert actual['union']==5016 and actual['reference_paths']==15434 and len(actual['versions'])==29
    assert {k:v['classes'] for k,v in actual['groups'].items()}==prior_classes
    branch=inventory.A/'exercise-companions.json'
    partial=[r for r in read(branch)['rows'] if any(a['status']=='partial' for a in r['exact_records'])]
    assert len(partial)==2
    files=read(MAN/'diy-systems-20261226.json')
    vocab=read(MAN/'diy-prefix-pairs-20261226.json')
    extra=read(MAN/'diy-systems-entry-20261226.json')
    assert extra['helper']==files['script'] and extra['script']==digest(ROOT/'research/reading/diy-systems-entry-20261226.py')
    assert len(extra['adapters'])==8 and sum(len(v['uses']) for v in extra['adapters'].values())==10
    identities={'coursework/assignment2-systems/requirements.txt':files['revisions'][-1]['files']['requirements.txt']['sha256'],
                'coursework/assignment3-scaling/tokenizer.json':vocab['pins']['assignment3-scaling/tokenizer.json']}
    updates=[]
    for item in partial:
        assert item['repository']==vocab['repository']==files['repository']==extra['repository']
        assert item['commit']==vocab['pin']==files['pin']==extra['commit']
        path=ROOT/'.references'/item['repository']/item['path']
        assert path.stat().st_size==item['bytes'] and digest(path)==identities[item['path']]
        updates.append(dict(path=item['path'],original=item['exact_records'],hash=identities[item['path']]))
    return dict(versions=29,positions=actual['reference_paths'],union=actual['union'],groups=actual['groups'],
                ledger=digest(branch),inventory=original['script'],additional=updates,
                cross_checks=digest(MAN/'diy-systems-entry-20261226.json'),new_tutorials=0)


def walk_site(folder):
    scope=import_module('scope-paths-20261214')
    items={r['id']:r for r in read(scope.SITE.CATALOG) if r['kind']!='navigation'}
    courses=sorted([k for k,row in items.items() if row['kind']=='course'],key=lambda k:items[k]['order'])
    assert len(courses)==180 and len({items[c]['part'] for c in courses})==17 and len(items)==549
    links=scope.links_for(folder,items)
    assert all(b in links[a]['pager'] and a in links[b]['pager'] for a,b in zip(courses,courses[1:]))
    channels=['main','prior','related']
    both=scope.walk(courses,links,channels)
    with_pager=scope.walk([courses[0]],links,channels+['pager'])
    assert set(both)==set(with_pager)==set(items)
    assert max(map(len,both.values()))==2
    return dict(courses=len(courses),parts=17,from_first=len(with_pager),adjacent=len(courses)-1,
                direct_noncourse=len(both)-len(courses),
                sha256=scope.sha256(json.dumps(links,sort_keys=True).encode()).hexdigest())


def verify(old,out):
    stage,build=prior.stage(out)
    initial,baseline=prior.stage(old)
    assert build['source']==REV and baseline['source']==OLD and build['driver']==digest(HERE/'physical-stage-20261214.py')
    previous,current=initial/'pages',stage/'pages'
    def pages(folder):
        return {p.relative_to(folder).as_posix() for p in (folder/'zh-cn').rglob('*.html')}
    names=pages(current)
    assert len(names)==556 and names==pages(previous)
    changed=[n for n in sorted(names) if prior.main_body(previous/n)!=prior.main_body(current/n)]
    assert changed==[n+'.html' for n in PAGES],changed[:8]
    for index,path in enumerate(changed):
        key=HEADINGS[index].encode()
        assert key not in prior.main_body(previous/path) and key in prior.main_body(current/path)
    logs=(out/'node.log').read_text('utf8').splitlines()
    assert all(test in logs for test in ('# tests 724','# pass 724','# fail 0','# cancelled 0','# skipped 0','# todo 0'))
    assert any('the quiz hides the label' in row and row.startswith('ok ') for row in logs)
    pkg=read(out/'package/receipt.json')
    sent=read(out/'transport.json')
    assert pkg==sent['prepared'] and pkg['rehearsal'] and pkg['commit']==REV
    assert not any(r['uploaded'] for r in [pkg,build,sent,read(stage/'manifest.json')])
    assert pkg['manifest_sha256']==build['manifest'] and pkg['git_objects']==build['git_objects']
    assert digest(out/'package'/pkg['package'])==pkg['gzip_sha256']
    assert sent['read_back']==pkg['tree_deployed'] and sent['local_http_responses']==30 and sent['tests']==19
    assert pkg['trees']['release']==read(old/'package/receipt.json')['trees']['release']
    assert digest(current/'labs/archive-checksums.txt')==digest(previous/'labs/archive-checksums.txt')
    search=read(out/'rehearsal-search.json')
    assert search['script']==digest(HERE/'compare-rehearsal-search.mjs')
    assert search['before']['commit']==OLD and search['current']['manifest']==build['manifest']
    assert search['before']['manifest']==baseline['manifest']
    assert search['empty']==read(old/'rehearsal-search.json')['empty']
    assert search['queries']==758 and search['targets']==92 and not search['unrouted']
    assert len(search['carried'])==33 and not search['changedTargets']
    assert len(search['deltas'])==10 and {r['query'] for r in search['deltas'] if r['first16Changed']}=={'单','单 单个','没换'}
    assert all(not r['drop'] and set(r['add'])<=set(ROUTES) for r in search['deltas'])
    assert search['current']['documents']==search['before']['documents']+2
    assert [r['top'][0] for r in search['extra']]==[ROUTES[0],ROUTES[1],ROUTES[1]]
    catalog=read(out/'catalog-title-check.json')
    assert catalog['script']==digest(HERE/'catalog-title-check-20261215.mjs')
    assert catalog['entry']==search['current']['index'] and catalog['commit']==REV
    assert sum(v['first'] for v in catalog['totals'].values())==556
    ui=read(out/'animal-ui.json')
    assert ui['revision']==REV and ui['script']==digest(SELF.with_suffix('.js')) and ui['proofs']==proofs()
    assert ui['manifest']==build['manifest'] and ui['runner']==digest(Path(prior.http.cli_run.__file__))
    assert ui['queries']==[row['query'] for row in search['extra'][:2]] and not ui['errors']
    assert [(r['width'],r['dark']) for r in ui['visits']]==[(320,True),(1440,False)]
    for row in ui['visits']:
        for label in ['quiz','environment']:
            assert [s['size'] for s in row[label]]==[17,22]
        for v in row['environment']:
            assert v['max']<=1 and v['page']<=1
        for v in row['quiz']:
            assert digest(out/v['shot'])==v['sha256'] and len(v['states'])==11
            assert all(v[name]['max']<=1 and v[name]['page']<=1 for name in ('layoutA','layoutB'))
    def chunks(root):
        return {p.name:p.stat().st_size for p in sorted((root/'assets/chunks').glob('*.js')) if p.stat().st_size>500000}
    report=dict(program=digest(SELF),baseline=OLD,stage=build,changed=changed,pages=len(names),layout=coverage(out),
                chunks=[chunks(previous),chunks(current)],node=dict(tests=724,log=digest(out/'node.log')),
                reading=assignments(),navigation=walk_site(current),ui=ui,
                catalog=dict(first=556,totals=catalog['totals'],receipt=digest(out/'catalog-title-check.json')),
                search=search,transport={k:sent[k] for k in ['read_back','lint','local_http_responses','tests','transferred']},
                transport_digest=digest(out/'transport.json'),uploaded=False)
    write(SELF.with_suffix('.json'),report)
    print(len(changed),len(search['deltas']),sent['read_back'])


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=4 or sys.argv[1] not in ('verify','browser','matrix'):
        raise SystemExit('matrix|browser OUT PLAYWRIGHT_CLI or verify PREVIOUS OUT')
    {'browser':browser,'verify':verify,'matrix':matrix}[sys.argv[1]](*(Path(p).resolve(strict=True) for p in sys.argv[2:]))
