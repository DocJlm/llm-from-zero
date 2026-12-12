"""Join the Lab200 receipts and recheck both article graphs against one Git revision."""
from collections import Counter
from html import unescape
from importlib import import_module
from pathlib import Path
import re
import subprocess
import sys
from zipfile import ZipFile

from part17_reader_zip import ROOT, HERE, digest, read, write

def file(tag):
    return HERE/f'script-state-{tag}.json'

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
    prior=read(HERE/'answer-return-code.json')['checks']
    added=[p for p in placements if p not in prior]
    assert all(p in placements for p in prior)
    assert sorted(p[0] for p in added)==['lab-script-state','paper-eliza']
    graph=import_module('context-routes')
    disclosures=import_module('exercise-entries')
    paths=graph.check(folders[0])
    assert paths==graph.check(folders[1]) and not paths['missing'] and paths['articles']==545
    assert len(paths['paths'])==365 and all(len(r)==2 for r in paths['paths'].values())
    entries=disclosures.audit(folders[0])
    assert entries==disclosures.audit(folders[1]) and not entries['literal_backticks']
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
    notices=record('notices')
    assert len(notices['matches'])==5 and notices['after']==digest(ROOT/notices['file'])
    for z in notices['matches']:
        assert digest(ROOT/z['path'])==z['sha256']
        with ZipFile(ROOT/z['path']) as archive:
            assert archive.read(z['entry'])==(ROOT/notices['file']).read_bytes()
    runner=import_module('script-state-review')
    assert record('appendix')==import_module('script-state-appendix').audit()
    reference=read(ROOT/runner.LAB/'observed.json')
    rows=[]
    minimum={}
    for mode,folder in [('normal',stage.parent/'normal'),('pages',stage/'pages')]:
        data=record('reader-'+mode)
        assert data['commit']==head and data['driver']==digest(Path(runner.__file__)) and data['checker']==digest(runner.SCRIPT)
        assert data['pages']=={s:digest(folder/'zh-cn'/(s+'.html')) for s in runner.PAGES}
        assert data['package']['replay']==digest(ROOT/runner.LAB/'observed.json')
        assert data['package']['sha256']==digest(folder/runner.ZIP)
        assert data['package']['altered_exit'] and data['package']['fresh_runs']==2
        runner.verify_ui(data,reference)
        for v in data['visits']:
            assert v['opened']==1 and v['math']>0
            assert all(v[k]['focused'] and v[k]['visible'] and v[k]['overflow']==0 for k in ['into','source','back','gpt'])
        dialog=record('dialog-'+mode)
        assert dialog['driver']==digest(HERE/'script-state-dialog.py') and dialog['port']==data['port']
        for k in ('han-titles','script-state-touch'):
            assert dialog[k]['script']==digest(HERE/(k+'.js')) and not dialog[k]['errors']
        assert len(dialog['han-titles']['cases'])==12 and all(c['focused'] and c['visible'] and c['page']==c['width'] for c in dialog['han-titles']['cases'])
        trace=dialog['script-state-touch']['trace']
        assert all(r['dark'] and r['coarse'] and r['overflow']==r['page']==0 for r in trace)
        assert trace[1]==trace[3] and trace[1]['reply']!=trace[2]['reply']
        rows.extend(data['cases'])
        palette=record('contrast-'+mode)
        assert palette['commit']==head
        assert palette['styles']=={n:digest(folder/'assets'/n) for n in palette['styles']}
        assert palette['driver']==digest(HERE/'script-state-contrast.py') and palette['checker']==digest(HERE/'script-state-contrast.js')
        minimum[mode]={k:min(c['ratio'] for c in palette[k].values()) for k in ['light','dark']}
        assert all(v>=4.5 for v in minimum[mode].values())
    before=record('contrast-before')
    assert before['checker']==palette['checker'] and before['dark']['.reply']['ratio']<1.2
    assert record('search')['commit']==head and record('verified')['content_commit']==head
    assert record('assets')['commit']==head and record('code')['commit']==head
    assert record('downloads')['archives']==record('verified')['rows']==192
    outcome=dict(commit=head,driver=digest(Path(__file__)),tests=tests['pass'],web_settings=len(rows),
                 compared_turns=sum(len(r['turns']) for r in rows),minimum=minimum,queries=record('search')['total'],
                 paths=digest(file('routes')),code=digest(file('code')),attachments=record('verified')['release_files'])
    write(file('summary'),outcome)
    print(outcome)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    stage=Path(sys.argv[1])
    sources(stage)
    confirm(stage)
