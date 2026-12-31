"""Verify that the result title and notice link can each be read below the mobile navigation."""
from importlib import import_module
from pathlib import Path
from unittest.mock import patch
import json
import sys
from part17_reader_zip import read,write,digest

probe=import_module('reader-probes-20261231')
SELF=Path(__file__).resolve()
JS=r"""async page=>{
  const {base,folder,items}=__CONFIG__
  const checks=[],errors=[]
  for(const [width,height,font] of [[320,720,22],[390,844,17]]){
    const ctx=await page.context().browser().newContext({
      viewport:{width,height},hasTouch:true,colorScheme:width===320?'dark':'light',locale:'zh-CN',
      reducedMotion:'reduce',acceptDownloads:true})
    try{
      const p=await ctx.newPage()
      p.setDefaultTimeout(15000)
      p.on('pageerror',e=>errors.push(String(e).slice(0,80)))
      p.on('request',q=>{if(/^https?:/.test(q.url())&&(!q.url().startsWith(base)||q.method()!=='GET'))errors.push('unexpected request')})
      await p.goto(base+'zh-cn/resources/',{waitUntil:'networkidle'})
      await p.evaluate(async size=>{
        document.documentElement.style.setProperty('--ev-doc-font-size',size+'px')
        await document.fonts.ready
      },font)
      const card=p.locator('main .archive-check')
      async function middle(loc){
        await loc.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
        await p.evaluate(()=>new Promise(f=>requestAnimationFrame(()=>requestAnimationFrame(()=>f()))))
      }
      async function tap(loc){await middle(loc);await loc.tap()}
      async function rect(loc){
        return loc.evaluate(el=>{
          const box=el.getBoundingClientRect()
          const lines=Array.from(el.getClientRects()).filter(b=>b.width&&b.height)
          const visible=lines.length>0&&lines.every(b=>b.top>=0&&b.bottom<=innerHeight&&b.left>=0&&b.right<=innerWidth&&
            el.contains(document.elementFromPoint(b.left+b.width/2,b.top+b.height/2)))
          return {top:Math.round(box.top),bottom:Math.round(box.bottom),lines:lines.length,visible}
        })
      }
      await tap(card.getByRole('button',{name:'粘贴摘要',exact:true}))
      for(const {sha,kind} of items){
        await card.locator('#zip-sha').fill(sha)
        await tap(card.locator('.check'))
        const result=card.locator('.identity.'+kind)
        const heading=result.locator('.verdict')
        await heading.waitFor()
        const initial=await rect(heading)
        const link=result.locator('.archive-notice a')
        const output=width+'-'+kind
        await middle(heading)
        const title=await rect(heading)
        await p.screenshot({path:folder+'/'+output+'-top.png',animations:'disabled'})
        await middle(link)
        const anchor=await rect(link)
        await p.screenshot({path:folder+'/'+output+'-link.png',animations:'disabled'})
        const event=p.waitForEvent('download')
        await link.tap()
        const dl=await event
        await dl.saveAs(folder+'/'+output+'.md')
        checks.push({width,height,font,kind,initial,title,anchor,output,
          name:dl.suggestedFilename(),text:await heading.innerText(),
          overflow:await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)})
      }
    }finally{await ctx.close()}
  }
  return {checks,errors}
}"""


def check(data):
    assert not data['uploaded'] and data['driver']==digest(SELF)
    out=data['ui']
    assert not out['errors'] and len(out['checks'])==4
    assert {(r['width'],r['font'],r['kind']) for r in out['checks']}=={
        (w,f,k) for w,f in [(320,22),(390,17)] for k in ['member','retired']}
    for row in out['checks']:
        assert row['title']['visible'] and row['anchor']['visible'] and row['overflow']<=1,row
        assert row['name']=='THIRD_PARTY_NOTICES.md'
        assert row['text']=={'member':'匹配包内文件','retired':'匹配历史版本'}[row['kind']]
    assert len(data['pictures'])==8 and len(set(data['pictures'].values()))==8
    assert len(data['files'])==4 and set(data['files'].values())=={digest(probe.archive.ROOT/probe.archive.NOTICE)}


def run(work,cli):
    repo,mark,stage=probe.site.locate(work)
    rows=read(work/'checked-archive.json')['data']['rows']
    names=['beat-preservation-workflow-v1.zip','two-counter-score-v2.zip']
    items=[dict(sha=r['sha256'],kind='member' if r['outer'] else 'retired')
           for r in rows if Path(r['path']).name in names]
    assert len(items)==2
    port=probe.http.PORT+28
    holder=work/'full-viewport'
    folder=holder/'output/playwright'
    folder.mkdir(parents=True,exist_ok=True)
    src=holder/'notice.js'
    args=dict(base=f'http://127.0.0.1:{port}/llm-from-zero/',folder=folder.as_posix(),items=items)
    src.write_text(JS.replace('__CONFIG__',json.dumps(args)),encoding='utf8')
    with patch.object(probe.http,'PORT',port),probe.http.serve(holder,stage/'pages'):
        ui=probe.http.cli_run.exercise(str(cli),src)
    data=dict(**mark,driver=digest(SELF),ui=ui,items=items,
              pictures={f.name:digest(f) for f in folder.glob('*.png')},
              files={f.name:digest(f) for f in folder.glob('*.md')})
    print(ui,flush=True)
    check(data)
    assert digest(stage/'manifest.json')==mark['manifest']
    write(work/'viewport.json',data)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    run(*(Path(a).resolve(strict=True) for a in sys.argv[1:]))
