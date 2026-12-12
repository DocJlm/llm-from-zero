"""Recompute the two local article graphs and join the two reader runs to the frozen plan."""
from html import unescape
from importlib import import_module
from pathlib import Path
import re
import subprocess
import sys
from zipfile import ZipFile

from part17_reader_zip import ROOT,HERE,digest,read,write
NAME='mod7-pairing'
LAB=ROOT/'labs/29-gpt-early/pairing'
FROZEN='ffff7339bdf068376f60d99dd773b480375a4eee'


def path(key):
    return HERE/f'{NAME}-{key}.json'


def data(key):
    return read(path(key))


def verify_site(stage,head):
    source=import_module('context-routes')
    exercises=import_module('exercise-entries')
    index=ROOT/'docs/.vitepress/theme/data/catalog.json'
    prior=read(HERE/'script-state-code.json')
    assert prior['catalog']==digest(index)
    pages={p['id']:p for p in read(index)}
    tree=subprocess.check_output(['git','ls-tree','-z','-r','-t',head,'--','labs'],cwd=ROOT)
    files={}
    for line in tree.split(b'\0'):
        if line:
            meta,key=line.decode('utf8').split('\t',1)
            files[key]=meta.split()
    assert {row[0] for row in prior['checks']}=={p['id'] for p in pages.values() if p.get('code')}
    results=[]
    for folder in [stage.parent/'normal',stage/'pages']:
        graph=source.check(folder)
        assert not graph['missing'] and all(len(r)==2 for r in graph['paths'].values())
        entries=exercises.audit(folder)
        assert not entries['literal_backticks'] and not entries['without_panels']
        for page_id,category,key,kind,oid in prior['checks']:
            page=pages[page_id]
            assert page['kind']==category and page['code']==key and files[key][1:]==[kind,oid]
            html=(folder/'zh-cn'/(page['slug']+'.html')).read_text('utf8')
            link='https://github.com/DocJlm/llm-from-zero/'+kind+'/main/'+key
            assert link==page['codeLink'] and link in {unescape(h) for h in re.findall(r'<a\b[^>]*?\bhref="([^"]+)"',html)}
        results.append((graph,entries))
    assert results[0]==results[1]
    write(path('routes'),graph)
    write(path('entries'),dict(commit=head,entries=entries,placements=prior['placements'],
           code_count=len(prior['checks']),code_reference=digest(HERE/'script-state-code.json'),catalog=digest(index),
           helper_digests={p.name:digest(p) for p in map(Path,[source.__file__,exercises.__file__])}))
    print(graph['articles'],graph['edges'],graph['reached'],flush=True)


def compare(stage):
    stamp=data('stage')
    head=stamp['commit']
    assert stamp['regular']==head==data('build')['commit']==data('test')['commit']
    assert digest(stage/'manifest.json')==stamp['manifest_sha256'] and not stamp['uploaded']
    assert stamp['git_objects']==import_module('joint-evidence-stage').inputs(head)
    assert data('test')['pass']==data('test')['tests'] and data('test')['skipped']==0
    assert import_module('joint-evidence-stage').git('merge-base',head,FROZEN)==FROZEN
    for n in ['pairs.py','PLAN.md','plan.json']:
        raw=subprocess.check_output(['git','show',FROZEN+':labs/29-gpt-early/pairing/'+n],cwd=ROOT)
        assert raw==(LAB/n).read_bytes()
    sys.path.insert(0,str(LAB))
    from check import check,encode
    scores,display=check(LAB/'observed.json')
    assert encode(scores)==(LAB/'summary.json').read_bytes()
    assert encode(display)==(ROOT/'docs/.vitepress/theme/data/mod7-pairs.json').read_bytes()
    cross=data('crosscheck')
    assert cross['observed']==digest(LAB/'observed.json') and cross['all_argmax_equal']
    assert cross['source']==digest(HERE/(NAME+'-crosscheck.py'))
    assert cross['separate_forward']==digest(HERE/'gpt-protocols-forward.py')
    assert cross['display']==digest(ROOT/'docs/.vitepress/theme/data/mod7-pairs.json')
    one=read(HERE.parent/'reading/mod7-alternatives-20261212.json')
    assert one['counts']['2']['original_only']==scores['original']['categories']['old_only']
    assert one['partitions']==scores['original']['alternative_split']
    bundle=data('bundle')
    assert bundle['sha256']==digest(ROOT/bundle['archive']) and bundle['checker']==digest(HERE/(NAME+'-bundle.py'))
    refit=data('refit')
    assert refit['checker']==digest(HERE/(NAME+'-refit.py')) and refit['zip']==bundle['sha256']
    assert refit['same_pairing_scores'] and refit['evaluation_rows']==900
    assert refit['setup']['seeds']==[run['seed'] for run in refit['runs']]==list(display['seeds'])
    for run in refit['runs']:
        original=read(LAB.parent/'mod7'/'reference'/str(run['seed'])/'receipt.json')
        repeat=run['retrained']
        assert all(run[k] for k in ('same_initial','same_final','same_trace'))
        assert not run['changed_predictions'] and not run['max_abs_score_delta']
        assert all(original[k]==repeat[k] for k in ['init_sha256','before','after','steps','parameters','losses_sha256'])
    with ZipFile(ROOT/bundle['archive']) as z:
        assert z.testzip() is None and len(z.namelist())==len(bundle['members'])
        for name,h in bundle['members'].items():
            if name!='START.txt':
                assert digest(ROOT/name)==h and z.read(NAME+'/'+name)==(ROOT/name).read_bytes()
    reader=import_module(NAME+'-reader')
    cases,old,search,packages=[],[],[],[]
    for mode,folder in [('normal',stage.parent/'normal'),('pages',stage/'pages')]:
        visit=data('reader-'+mode)
        assert visit['checker']==digest(HERE/(NAME+'-reader.js')) and visit['driver']==digest(Path(reader.__file__))
        assert visit['commit']==head and not visit['errors']
        assert visit['inputs']=={s:digest(folder/'zh-cn'/(s+'.html')) for s in reader.PAGES}
        web_path=Path(bundle['archive']).relative_to('docs/public')
        assert digest(folder/web_path)==visit['package']['zip']==bundle['sha256']
        assert visit['package']['damaged_copy_exit'] and visit['package']['tests']==5
        packages.append(visit['package'])
        raw=read(stage.parent/('reader-'+mode+'.json'))
        assert reader.validate(raw,read(LAB/'observed.json'))==visit['views']
        assert all(digest(stage.parent/f)==h for f,h in visit['screens'].items())
        for v in visit['views']:
            assert v['arrival']['visible'] and v['arrival']['focus'] and not v['size']['bad']
            cases.append(v['answer_cells'])
            old.append(v['original_states'])
        dialog=data('dialog-'+mode)
        assert dialog['driver']==digest(HERE/(NAME+'-dialog.py')) and dialog['port']==visit['port']
        for key in ['han-titles',NAME+'-touch']:
            assert not dialog[key]['errors'] and dialog[key]['script']==digest(HERE/(key+'.js'))
        search.extend(dialog['han-titles']['cases'])
        assert all(c['focused'] and c['visible'] and c['page']==c['width'] for c in search)
        touch=dialog[NAME+'-touch']['trace']
        assert touch[0]['seed37'][1:]==['5','6','两边都对'] and touch[1]['seed37'][1:]==['6','5','两边都错']
        assert all(t['dark'] and t['coarse'] and not max(t['overflow']) for t in touch)
    assert packages[0]==packages[1] and len(search)==24 and sum(cases)==5400 and sum(old)==800
    assert data('assets')['commit']==data('search')['commit']==head==data('verified')['content_commit']
    assert data('search')['plan']==digest(path('search-cases'))
    assert data('verified')['rows']==data('downloads')['archives']==193
    assert digest(ROOT/'docs/public/labs/gpt-protocols/gpt-protocols.zip')==one['archive']
    verify_site(stage,head)
    result=dict(commit=head,predefined_at=FROZEN,driver=digest(Path(__file__)),paired_cells=sum(cases),
                refit_steps=sum(r['retrained']['steps'] for r in refit['runs']),refit=digest(path('refit')),
                original_states=sum(old),keyboard_searches=len(search),page_count=data('verified')['builds'][0]['pages'],
                tests=data('test')['pass'],searches=data('search')['total'],paired_zip=digest(ROOT/bundle['archive']),
                paths=digest(path('routes')),entries=digest(path('entries')))
    write(path('verified-study'),result)
    print(result)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    compare(Path(sys.argv[1]))
