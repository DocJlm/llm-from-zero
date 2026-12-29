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
          const box=main.locator('.probe-patch')
          const prev=[-1,-1,-1]
          for(const [k,r] of Object.entries(cases.variants)){
            const state=k.split(',').map(Number)
            for(const [i,v] of state.entries())if(prev[i]!==v){
              await press(box.locator('.controls>div').nth(i).locator('button').nth(v+1))
              prev[i]=v
            }
            const got=await box.evaluate(el=>Array.from(el.querySelectorAll('button[aria-pressed=true],.equation,.current,.kv b'),v=>v.innerText))
            const [a,b]=state
            const expected=[...state.map(String),'2 × ('+a+') + ('+b+') = '+r.score,String(r.score),r.leader,r.change?'+'+r.change:'0',
              r.recovery,r.natural?'是':'否',r.reference?'是':'否']
            check(JSON.stringify(got)===JSON.stringify(expected),[k,got,expected])
            check(await box.evaluate(el=>Array.from(el.querySelectorAll('button,.kv,.result,.quiet,.axis')).every(v=>v.scrollWidth<=v.clientWidth+1)),[width,px,k])
            record(k,got)
            if(k===(px===17?'1,-1,-1':'1,1,-1'))await capture(box,'patch'+px)
          }
          await press(box.locator('.reset'))
          const got=await box.locator('.axis .current').innerText()
          check(got==='-3',got)
          record('reset',got)
          await p.evaluate(()=>{
            window.copied=[]
            Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async s=>{window.copied.push(s)}}})
          })
          const cmds=["from math import exp\n\ntrain = [(1, 1), (-1, -1)]\ncontrol = [(1, -1), (-1, 1)]\n\ndef prob(w, x):\n    return 1 / (1 + exp(-w * x))\n\nfor col in (0, 1):\n    w = 0.0\n    for _ in range(8):\n        grad = 0.0\n        for row in train:\n            x = row[col]\n            y = int(row[0] == 1)\n            grad += (prob(w, x) - y) * x\n        w -= 0.5 * grad / len(train)\n\n    def hits(rows):\n        return sum((prob(w, row[col]) > 0.5) == (row[0] == 1)\n                   for row in rows)\n\n    print((\"a\", \"c\")[col], round(w, 6), hits(train), hits(control))"]
          const blocks=main.locator('div[class*="language-"]').filter({hasText:'def prob(w, x)'})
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
        check(await main.locator('a[href*=".zip"]').count()===0,id)
      }
    }finally{await ctx.close()}
  }
  return {visits,errors,links,states}
}
