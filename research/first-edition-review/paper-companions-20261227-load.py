"""Measure a fresh local navigation to the reading directory, before any search or scroll."""
from pathlib import Path
from importlib import import_module
import sys,json
from part17_reader_zip import digest,read,write
review=import_module('paper-companions-20261227')
SELF=Path(__file__).resolve()
JS="""async page=>{
 const base=__URL__, results=[]
 for (const width of [320,1280]){
  const ctx=await page.context().browser().newContext({viewport:{width,height:820},hasTouch:width===320})
  try {
   const p=await ctx.newPage()
   await p.addInitScript(()=>performance.setResourceTimingBufferSize(3000))
   const errors=[],responses=[]
   p.on('pageerror',err=>errors.push(err.message.slice(0,150)))
   p.on('response',r=>{
     const u=new URL(r.url())
     if(u.origin!==new URL(base).origin||r.status()>=400)errors.push(u.pathname)
     if(u.pathname.endsWith('.js'))responses.push(u.pathname)
   })
   await p.goto(base+'zh-cn/papers/',{waitUntil:'networkidle'})
   await p.locator('#filter-paper').waitFor()
   await p.evaluate(()=>document.fonts.ready)
   const snapshot=await p.evaluate(()=>{
     const summarize=e=>({path:new URL(e.name).pathname,kind:e.initiatorType,transfer:e.transferSize,encoded:e.encodedBodySize,decoded:e.decodedBodySize})
     const resources=performance.getEntriesByType('resource').filter(e=>e.name.startsWith('http')).map(summarize)
     const doc=summarize(performance.getEntriesByType('navigation')[0])
     return {doc,resources,links:document.querySelectorAll('.directory-group li small a').length}
   })
   results.push({width,...snapshot,responses,errors})
  } finally {await ctx.close()}
 }
 return {results}
}"""

def check(work,cli):
    site,b=review.locate(work)
    root=site/'pages'
    http=review.checks.http
    assert read(work/'directory-browser.json')['manifest']==b['manifest']
    entry=work/'read-first.js'
    key='/llm-from-zero/'
    url=f'http://127.0.0.1:{http.PORT}'+key
    entry.write_text(JS.replace('__URL__',json.dumps(url)),'utf8')
    with http.serve(work,root):
        rows=http.cli_run.exercise(str(cli),entry)['results']
    assert [r['width'] for r in rows]==[320,1280]
    scripts={key+f.relative_to(root).as_posix():f.stat().st_size for f in (root/'assets').rglob('*.js')}
    large={name:n for name,n in scripts.items() if n>500000}
    assert any('@localSearchIndexroot.' in name for name in large)
    for row in rows:
        assert not row['errors'] and row['links']==184
        res=row['resources']
        js=[e for e in res if e['path'].endswith('.js')]
        assert js and sorted(e['path'] for e in js)==sorted(row.pop('responses'))
        assert row['doc']['decoded']==(root/'zh-cn/papers/index.html').stat().st_size
        for e in js:
            assert e['decoded']==scripts[e['path']] and e['encoded']>0,(e['path'],e['decoded'])
        summary=dict(scripts=len(js),transfer=sum(e['transfer'] for e in js),
                     encoded=sum(e['encoded'] for e in js),decoded=sum(e['decoded'] for e in js),
                     search=[e['path'] for e in res if '/assets/search/' in e['path'] or '@localSearchIndexroot' in e['path']],
                     large=[e['path'] for e in js if e['path'] in large],
                     largest=max(js,key=lambda e:e['decoded']))
        row['summary']=summary
        print(row['width'],len(res),summary,flush=True)
    target=SELF.with_suffix('.json')
    assert not target.exists()
    write(target,dict(program=digest(SELF),driver=digest(review.SELF),source=b['source'],manifest=b['manifest'],
                      uploaded=False,scope='loopback before interaction',files=len(scripts),large=large,visits=rows))


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    check(*[Path(v).resolve(strict=True) for v in sys.argv[1:]])
