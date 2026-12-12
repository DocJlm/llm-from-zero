"""Join the Lab201 receipts and recheck both article graphs against one Git revision."""
from collections import Counter
from html import unescape
from importlib import import_module
from pathlib import Path
import re
import subprocess
import sys

from part17_reader_zip import ROOT, HERE, digest, read, write

def file(tag):
    return HERE/f'meta-step-{tag}.json'

def record(tag):
    return read(file(tag))

def sources(stage):
    head=record('stage')['commit']
    def git(*args):
        return subprocess.check_output(['git',*args],cwd=ROOT)
    catalog=ROOT/'docs/.vitepress/theme/data/catalog.json'
    assert git('show',head+':docs/.vitepress/theme/data/catalog.json')==catalog.read_bytes()
    names={}
    for line in git('ls-tree','-z','-r','-t',head,'--','labs').split(b'\0'):
        if line:
            meta,path=line.decode('utf8').split('\t',1)
            names[path]=meta.split()
    pages=read(catalog)
    placements=[]
    folders=[stage.parent/'normal',stage/'pages']
    for p in pages:
        name=p.get('code')
        if not name:
            assert p['kind']!='lab' and not p.get('codeLink')
            continue
        mode,kind,oid=names[name]
        assert (mode,kind) in [('040000','tree'),('100644','blob'),('100755','blob')]
        expected='https://github.com/DocJlm/llm-from-zero/'+kind+'/main/'+name
        assert p['codeLink']==expected
        for folder in folders:
            text=(folder/'zh-cn'/(p['slug']+'.html')).read_text('utf8')
            assert expected in {unescape(h) for h in re.findall(r'<a\b[^>]*?\bhref="([^"]+)"',text)},p['slug']
        placements.append([p['id'],p['kind'],name,kind,oid])
    prior=read(HERE/'script-state-code.json')['checks']
    added=[p for p in placements if p not in prior]
    assert all(p in placements for p in prior)
    assert sorted(p[0] for p in added)==['lab-meta-step','paper-maml']
    graph=import_module('context-routes')
    disclosures=import_module('exercise-entries')
    paths=graph.check(folders[0])
    assert paths==graph.check(folders[1]) and not paths['missing'] and paths['articles']==547
    assert len(paths['paths'])==367 and all(len(r)==2 for r in paths['paths'].values())
    entries=disclosures.audit(folders[0])
    assert entries==disclosures.audit(folders[1]) and not entries['literal_backticks'] and not entries['without_panels']
    write(file('routes'),paths)
    write(file('code'),dict(commit=head,checker=digest(Path(__file__)),catalog=digest(catalog),
          labs=git('rev-parse',head+':labs').decode().strip(),checks=placements,entries=entries,
          placements=dict(Counter(r[1] for r in placements)),distinct_targets=len(set(r[2] for r in placements)),
          helpers={p.name:digest(p) for p in [Path(graph.__file__),Path(disclosures.__file__)]}))
    print('routes',paths['reached'],paths['edges'],'links',len(placements),flush=True)


def confirm(stage):
    stamp=record('stage')
    head=stamp['commit']
    assert not stamp['uploaded'] and stamp['regular']==head==record('build')['commit']
    assert digest(stage/'manifest.json')==stamp['manifest_sha256']
    assert import_module('joint-evidence-stage').inputs(head)==stamp['git_objects']
    tests=record('test')
    assert tests['commit']==head and tests['tests']==tests['pass'] and not tests['skipped']
    module=import_module('meta-step-reader')
    original=read(ROOT/module.LAB/'observed.json')
    packages=[]
    rows=searches=0
    for mode,folder in [('normal',stage.parent/'normal'),('pages',stage/'pages')]:
        data=record('reader-'+mode)
        assert data['commit']==head and data['driver']==digest(Path(module.__file__))
        assert data['checker']==digest(module.SCRIPT)
        assert data['pages']=={s:digest(folder/'zh-cn'/(s+'.html')) for s in module.PAGES}
        assert data['search_script']==digest(HERE/'han-titles.js')
        assert data['package']['replay']==digest(ROOT/module.LAB/'observed.json')
        assert data['package']['sha256']==digest(folder/module.ZIP)==digest(stage.parent/(mode+'.zip'))
        assert data['package']['altered_exit'] and data['package']['fresh_runs']==2
        assert all(digest(stage.parent/p)==h for p,h in data['screens'].items())
        assert all(r['focused'] and r['page']==r['width'] and r['visible'] for r in data['search']['cases'])
        module.verify(data,original)
        packages.append(data['package'])
        searches+=len(data['search']['cases'])
        rows+=len(data['cases'])
    assert rows==120 and searches==24 and packages[0]==packages[1]
    assert record('assets')['commit']==record('search')['commit']==head==record('verified')['content_commit']
    assert record('search')['plan']==digest(file('search-cases'))
    assert record('verified')['rows']==record('downloads')['archives']==194
    sources(stage)
    report=dict(commit=head,checker=digest(Path(__file__)),tests=tests['pass'],settings=rows,keyboard_searches=searches,
                searches=record('search')['total'],site=record('verified')['builds'][0],package=packages[0],
                code_links=len(record('code')['checks']),routes=record('routes')['reached'],
                receipts={k:digest(file(k)) for k in ('build','stage','test','reader-normal','reader-pages',
                          'search','code','routes','verified','release','downloads','assets')})
    write(file('verified-study'),report)
    print(head,report['site'],rows,searches,flush=True)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    confirm(Path(sys.argv[1]))
