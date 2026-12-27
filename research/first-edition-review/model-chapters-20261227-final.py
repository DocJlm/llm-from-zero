"""Repeat the complete four-chapter run with additional measurements of each comparison cell."""
from importlib import import_module
from html import unescape
from pathlib import Path
import re
import sys
from part17_reader_zip import HERE,ROOT,read,write,digest

SELF=Path(__file__).resolve()
review=import_module('model-chapters-20261227')
source,prior=review.source,review.prior
pins,query=review.pins,review.query
baselinePath=review.SELF.with_suffix('.json')
earlier=read(baselinePath)
assert earlier['program']==digest(review.SELF) and not earlier['uploaded']
assert earlier['browser']['script']==digest(review.script)
assert earlier['current']['script']==digest(query)
search=review.search


def graph(work):
    site,b=prior.locate(work)
    prior.graph(work)
    baseline=read(work/'directory-checked.json')
    assert baseline['driver']==digest(prior.SELF) and baseline['manifest']==b['manifest']
    proof=read(source.SELF.with_suffix('.json'))
    assert proof['program']==digest(source.SELF)
    found=[f for f in site.rglob('star-surface-workflow-v1.zip') if f.is_file()]
    assert len(found)==1 and digest(found[0])==proof['archive']
    replayed=source.replay(found[0])
    edits=[k for k,v in proof['docs'].items() if replayed['docs'][k]!=v]
    assert edits==source.PAGES[:2]
    assert {**proof,'docs':replayed['docs']}==replayed
    articles={}
    covered=set()
    for name in source.PAGES:
        file=ROOT/name
        assert digest(file)==replayed['docs'][name]
        slug=file.relative_to(ROOT/'docs').with_suffix('.html')
        html=(site/'pages'/slug).read_text('utf8')
        ids=set(pins)&set(re.findall(r'\bid="([^"]+)"',html))
        assert ids and covered.isdisjoint(ids)
        covered.update(ids)
        urls={unescape(x) for x in re.findall(r'\bhref="([^"]+)"',html)}
        assert all(u in urls for u in replayed['newReferences'][name])
        articles[name]=dict(anchors=sorted(ids),links=replayed['newReferences'][name],rendered=digest(site/'pages'/slug))
        last=earlier['rendered']['articles'][name]
        assert all(articles[name][k]==last[k] for k in ('anchors','links'))
    assert covered==set(pins)
    network=read(HERE/'fourteen-links-20261227.json')
    assert network['program']==digest(HERE/'fourteen-links-20261227.py')
    assert network['prior']==digest(source.SELF.with_suffix('.json')) and network['released']
    assert network['placements']==sum(len(v['links']) for v in articles.values())==14
    assert set(network['checked'])=={s.split('#')[0] for v in articles.values() for s in v['links']}
    assert all(v[-1]['status']==200 and v[-1]['outcome']=='html_title' for v in network['checked'].values())
    print('rendered',len(articles),len(covered),flush=True)
    write(work/'examples-checked.json',dict(manifest=b['manifest'],program=digest(SELF),
          articles=articles,lessonChecks=digest(source.SELF.with_suffix('.json')),stagedZip=proof['archive'],
          docs=replayed['docs'],style=digest(ROOT/'docs/.vitepress/theme/style.css'),sources=digest(HERE/'fourteen-links-20261227.json')))


GUARD=r"""          const box=t.closest('.model-comparison')
          if(!box)throw Error('missing comparison')
          const b=box.getBoundingClientRect()
          const cells=[...t.querySelectorAll('td,th')]
          const clipped=cells.filter(td=>{
            const r=td.getBoundingClientRect()
            return r.left<b.left-1||r.right>b.right+1||td.scrollWidth>td.clientWidth+1
          }).length
          const fragments=[]
          for(const td of t.querySelectorAll('td')){
            const n=td.firstChild
            if(n?.nodeType!==3)continue
            for(const token of n.data.matchAll(/\d[\d.,]*\d%?|\d%?/g)){
              const range=document.createRange()
              range.setStart(n,token.index)
              range.setEnd(n,token.index+token[0].length)
              if(range.getClientRects().length!==1)fragments.push(token[0])
            }
          }
          const page=document.documentElement.scrollWidth-innerWidth
          if(delta||page>1||clipped||fragments.length)throw Error(JSON.stringify({delta,page,clipped,fragments}))
          const all={cells:cells.length,clipped,fragments,page,width:b.width}
"""


def guarded(work):
    original=review.script.read_text('utf8')
    line='          return {rows:t.querySelectorAll'
    assert original.count(line)==1
    return original.replace(line,GUARD+line.replace('{rows:', '{...all,rows:'))


def browser(work,cli):
    # Use the unmodified test for navigation and example checks. Only extend the cell measurements.
    text=guarded(work)
    review.script=work/'mobile-test.js'
    review.script.write_text(text,'utf8')
    review.browser(work,cli)


def finish(work):
    _,b=prior.locate(work)
    script=work/'mobile-test.js'
    assert script.read_text('utf8')==guarded(work)
    report=dict(build=b,program=digest(SELF),uploaded=False,previous=digest(baselinePath),sourceCheck=digest(prior.SELF))
    for key,stem in [('graph','directory-checked'),('rendered','examples-checked'),('queries','steps-search'),
                     ('previousTerms','area-sections'),('voice','voice-sections'),('models','revisions-model'),
                     ('reading','companion-terms'),('current','chapter-terms'),('browser','chapters-browser')]:
        check=read(work/(stem+'.json'))
        assert check['manifest']==b['manifest']
        report[key]=check
    assert report['rendered']['program']==digest(SELF) and report['graph']['driver']==digest(prior.SELF)
    assert report['current']['script']==digest(query) and report['browser']['script']==digest(script)
    assert all(digest(work/pic['file'])==pic['sha256'] for pic in report['browser']['pictures'])
    assert all(digest(work/(k+'.log'))==v['log'] for k,v in b['logs'].items())
    tables=[v['tables'] for v in report['browser']['visits']]
    assert len(tables)==4 and all(len(group)==3 for group in tables)
    assert all(not t['delta'] and not t['clipped'] and not t['fragments'] for group in tables for t in group)
    assert [r['rank'] for r in report['current']['rows']]==[1]*8
    assert [v['tables'][0]['delta'] for v in earlier['browser']['visits']]==[129,59,0,0]
    write(work/'reviewed.json',report)
    (work/'reviewed.json').replace(work/'verified.json')


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    {'graph':graph,'search':search,'browser':browser,'finish':finish}[sys.argv[1]](*[Path(t).resolve(strict=True) for t in sys.argv[2:]])
