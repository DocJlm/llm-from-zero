async page=>{
  const {base,slugs,cases,folder}=__CONFIG__
  const visits=[],errors=[],states=[],links=[]
  const check=(ok,msg)=>{if(!ok)throw Error(JSON.stringify(msg).slice(0,420))}
  for (const width of [320,1280]){
    const touch=width===320
    const ctx=await page.context().browser().newContext({viewport:{width,height:touch?780:920},
      hasTouch:touch,reducedMotion:'reduce',locale:'zh-CN'})
    try{
      const p=await ctx.newPage()
      p.setDefaultTimeout(8000)
      p.on('pageerror',e=>errors.push(e.message.slice(0,140)))
      p.on('response',r=>{if (r.status()>=400)errors.push([r.status(),r.url().slice(base.length)])})
      p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text().slice(0,140))})
      const press=async el=>{
        await el.evaluate(e=>e.scrollIntoView({block:'center',behavior:'instant'}))
        if(touch)await el.tap()
        else await el.press('Enter')
      }
      const main=p.locator('main')
      for(const [key,slug] of Object.entries(slugs)){
        const id=Number(key)
        await p.emulateMedia({colorScheme:'light'})
        check((await p.goto(base+slug,{waitUntil:'networkidle'})).ok(),slug)
        await p.evaluate(()=>document.fonts.ready)
        for(const px of [17,22]){
          await p.emulateMedia({colorScheme:px===22?'dark':'light'})
          await p.waitForFunction(n=>document.documentElement.classList.contains('dark')===(n===22),px)
          await p.evaluate(n=>document.documentElement.style.setProperty('--ev-doc-font-size',n+'px'),px)
          const capture=async (box,flag)=>{
            const original=p.viewportSize()
            const height=Math.ceil((await box.boundingBox()).height)+300
            if(height>original.height)await p.setViewportSize({width,height})
            await box.evaluate(e=>e.scrollIntoView({block:'center',behavior:'instant'}))
            await box.screenshot({path:folder+'/'+id+'-'+width+'-'+flag+'.png',animations:'disabled'})
            if(height>original.height)await p.setViewportSize(original)
          }
          const record=(...values)=>states.push([width,px,id,...values])
          const question=main.locator('details summary').last()
          await press(question)
          check(await question.evaluate(e=>e.parentElement.open)===(px===17),id)
          record('exercise',px===17)
          const box=main.locator('.window-target')
          for(const [k,r] of Object.entries(cases.variants)){
            const [stride,pos]=k.split('-').map(Number)
            if(pos===1)await press(box.locator('.strides button').nth([1,3,4].indexOf(stride)))
            await press(box.locator('.positions button').nth(pos-1))
            const got=await box.evaluate(el=>[el.querySelector('.positions [aria-pressed=true]').getAttribute('aria-label'),
              el.querySelector('.strides [aria-pressed=true]').innerText,...Array.from(el.querySelectorAll('.kv b'),v=>v.innerText)])
            const expected=['位置 '+pos+'，'+r.target,stride+' 格',pos+' · '+r.target,r.context,r.loss,r.targets+' / 8',r.ppl,r.bpb]
            check(JSON.stringify(got)===JSON.stringify(expected),[k,got,expected])
            check(await box.evaluate(el=>Array.from(el.querySelectorAll('button,.kv,.result,.quiet')).every(v=>v.scrollWidth<=v.clientWidth+1)),[width,px,k])
            record(k,got)
            if(k===(px===17?'1-4':'4-4'))await capture(box,'target'+px)
          }
          await p.evaluate(()=>{
            window.copied=[]
            Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async s=>{window.copied.push(s)}}})
          })
          const cmds=["import torch\nfrom torch.nn.functional import cross_entropy\n\np = torch.tensor([[0.5, 0.5], [0.75, 0.25]], dtype=torch.float64)\nx = p.log()\nids = torch.tensor([0, 1])\none_hot = torch.eye(2, dtype=x.dtype)\nw = x.new_tensor([1, 3])\n\nfor labels in (ids, one_hot):\n    parts = cross_entropy(x, labels, weight=w, reduction=\"none\")\n    mean = cross_entropy(x, labels, weight=w)\n    print([round(v, 6) for v in parts.tolist()], round(mean.item(), 6))"]
          const blocks=main.locator('div[class*="language-"]').filter({hasText:'from torch.nn.functional import cross_entropy'})
          check(await blocks.count()===1,[id,'commands'])
          for(const [i,expected] of cmds.entries()){
            const block=blocks.nth(i)
            await block.hover()
            await press(block.locator('button.copy'))
            await p.waitForFunction(n=>window.copied.length===n,i+1)
            const value=await p.evaluate(n=>window.copied[n],i)
            check(value.trimEnd()===expected,[i,value.slice(0,120),expected.slice(0,120)])
            record('command',i,value.trimEnd())
          }
          const delta=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
          check(delta<=1,[id,width,px,delta])
          visits.push([width,px,id,delta])
        }
        for(const el of await main.locator('a[href*=".zip"]').all()){
          const url=await el.evaluate(e=>e.href)
          check(url.startsWith(base),url)
          const label=await el.evaluate(e=>e.nextElementSibling?.innerText||'')
          check(label.includes('97.7 KB'),[url,label])
          const result=await p.evaluate(async path=>{
            const res=await fetch(path,{cache:'no-store'})
            if(!res.ok)throw Error(path)
            const blob=await res.arrayBuffer()
            const hash=await crypto.subtle.digest('SHA-256',blob)
            return [blob.byteLength,Array.from(new Uint8Array(hash),n=>n.toString(16).padStart(2,'0')).join('')]
          },url)
          check(result[1]===cases.packages[url.slice(base.length)].sha256,result)
          links.push([width,id,url.slice(base.length),...result])
        }
      }
    }finally{await ctx.close()}
  }
  return {visits,errors,links,states}
}
