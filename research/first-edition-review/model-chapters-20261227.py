"""Validate four chapter edits on one author build. Keep the previous directory and search tests."""
from importlib import import_module
from html import unescape
from pathlib import Path
from hashlib import sha256
import json
import re
import subprocess
import sys
from part17_reader_zip import HERE,ROOT,read,write,digest

SELF=Path(__file__).resolve()
source=import_module('channels-and-steps-20261227')
prior=import_module('paper-companions-20261227')
qa=prior.checks
script=SELF.with_name(SELF.stem+'-browser.js')
query=SELF.with_suffix('.mjs')
pins=['four-headers','read-back-material','one-new-texel','logits-and-rows','joint-step-counts','handoff-interval']


def graph(work):
    site,b=prior.locate(work)
    prior.graph(work)
    baseline=read(work/'directory-checked.json')
    assert baseline['driver']==digest(prior.SELF) and baseline['manifest']==b['manifest']
    proof=read(source.SELF.with_suffix('.json'))
    assert proof['program']==digest(source.SELF)
    found=[f for f in site.rglob('star-surface-workflow-v1.zip') if f.is_file()]
    assert len(found)==1 and digest(found[0])==proof['archive']
    assert source.replay(found[0])==proof
    articles={}
    covered=set()
    for name in source.PAGES:
        file=ROOT/name
        assert digest(file)==proof['docs'][name]
        slug=file.relative_to(ROOT/'docs').with_suffix('.html')
        html=(site/'pages'/slug).read_text('utf8')
        anchors=set(re.findall(r'\bid="([^"]+)"',html))
        ids=set(pins)&anchors
        assert ids and covered.isdisjoint(ids)
        covered.update(ids)
        urls={unescape(x) for x in re.findall(r'\bhref="([^"]+)"',html)}
        assert all(u in urls for u in proof['newReferences'][name])
        articles[name]=dict(anchors=sorted(ids),links=proof['newReferences'][name],rendered=digest(site/'pages'/slug))
    assert covered==set(pins)
    assert sum(len(v['links']) for v in articles.values())==14
    print('rendered',len(articles),len(covered),flush=True)
    write(work/'examples-checked.json',dict(manifest=b['manifest'],program=digest(SELF),
          articles=articles,lessonChecks=digest(source.SELF.with_suffix('.json')),stagedZip=proof['archive']))


def search(work):
    prior.search(work)
    b=read(work/'build.json')
    subprocess.run(['node',query,work],check=True,cwd=ROOT)
    issued=read(work/'chapter-terms.json')
    assert issued['index']==read(work/'steps-search.json')['titles']['entry']
    assert issued['manifest']==b['manifest'] and len(issued['rows'])==8
    assert {r['target'].split('#')[1] for r in issued['rows']}==set(pins)


def browser(work,cli):
    site,b=prior.locate(work)
    http=qa.http
    launch=work/'lesson-review.js'
    opts=dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/zh-cn/',folder=work.as_posix())
    launch.write_text(script.read_text('utf8').replace('__CONFIG__',json.dumps(opts)),'utf8')
    with http.serve(work,site/'pages'):
        obs=http.cli_run.exercise(str(cli),launch)
    assert not obs['errors'],obs['errors'][:3]
    assert [r['width'] for r in obs['visits']]==[320,390,768,1280]
    assert len(obs['pictures'])==16
    proof=read(source.SELF.with_suffix('.json'))
    for row in obs['visits']:
        assert row['opened'] and row['followed']
        assert all(t['overflow']<=1 and t['bottom']>0 for t in row['headings'])
        assert {q['id'] for q in row['headings']}==set(pins)
        for k in ['triangle','timing']:
            snippet=row.pop(k)
            assert sha256((snippet.rstrip()+'\n').encode()).hexdigest()==proof[k],k
            row[k]=proof[k]
    for pic in obs['pictures']:pic['sha256']=digest(work/pic['file'])
    obs.update(manifest=b['manifest'],script=digest(script))
    print([(r['width'],r['opened'],r['followed'],len(r['headings'])) for r in obs['visits']],flush=True)
    write(work/'chapters-browser.json',obs)


def finish(work):
    _,b=prior.locate(work)
    report=dict(build=b,program=digest(SELF),uploaded=False,sourceCheck=digest(prior.SELF))
    for key,stem in [('graph','directory-checked'),('rendered','examples-checked'),('queries','steps-search'),
                     ('previous','area-sections'),('voice','voice-sections'),('models','revisions-model'),
                     ('reading','companion-terms'),('current','chapter-terms'),('browser','chapters-browser')]:
        check=read(work/(stem+'.json'))
        assert check['manifest']==b['manifest']
        report[key]=check
    assert report['rendered']['program']==digest(SELF) and report['graph']['driver']==digest(prior.SELF)
    assert report['current']['script']==digest(query) and report['browser']['script']==digest(script)
    assert all(digest(work/pic['file'])==pic['sha256'] for pic in report['browser']['pictures'])
    assert all(digest(work/(k+'.log'))==v['log'] for k,v in b['logs'].items())
    write(work/'reviewed.json',report)
    (work/'reviewed.json').replace(work/'verified.json')


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    {'graph':graph,'search':search,'browser':browser,'finish':finish}[sys.argv[1]](*[Path(t).resolve(strict=True) for t in sys.argv[2:]])
