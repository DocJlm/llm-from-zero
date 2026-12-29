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
          const box=main.locator('.delivery-clock')
          const diagram=main.locator('.teaching-diagram')
          const svg=diagram.locator('svg')
          await svg.waitFor({state:'visible',timeout:18000})
          for (const label of ['界面','应用调用层','协议适配器','模型服务','请求取消']) check((await svg.textContent()).includes(label),label)
          const summary=diagram.locator('summary')
          await press(summary)
          check((await diagram.locator('pre').innerText()).includes('sequenceDiagram'),'sequence')
          await press(summary)
          record('diagram',await diagram.locator('details').evaluate(v=>v.open))
          const timeline=box.locator('.timeline button')
          async function verify(key,j,r) {
            const actual=await box.locator('.time b,.time span,.kv b').allInnerTexts()
            const expected=['第 '+r[0]+' 秒','剩 '+r[1]+' 秒',...r.slice(2,6),r[6]===null?'待定':r[6]+' 秒']
            check(JSON.stringify(expected)===JSON.stringify(actual),[key,j,expected,actual])
            check(await timeline.nth(j).getAttribute('aria-pressed')==='true',[key,j,'pressed'])
            const ok=await box.evaluate(el=>Array.from(el.querySelectorAll('button,.time,.result,.event,.kv')).every(v=>v.scrollWidth<=v.clientWidth+1))
            check(ok,[width,px,key,j])
            record(key,j,actual)
          }
          for(const [key,events] of Object.entries(cases.variants)){
            const [start,end]=key.split('/').map(Number)
            if(start||end===0)await press(box.locator('.first button').nth(start))
            if(!start)await press(box.locator('.last button').nth(end))
            check(await box.locator('.last button').count()===(start?0:8),key)
            check(await timeline.count()===events.length,key)
            for(let j=events.length-1;j>=0;j--){
              if(j<events.length-1)await press(timeline.nth(j))
              await verify(key,j,events[j])
              if(key===(px===17?'0/3':'0/7')&&j===events.length-1)await capture(box,'clock'+px)
            }
          }
          await press(box.locator('.first button').first())
          const steps=box.locator('.move button')
          for(const [i,j] of [[0,5],[2,0],[1,1]]){
            await press(steps.nth(i))
            await verify('nav'+i,j,cases.variants['0/0'][j])
          }
          const delta=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
          check(delta<=1,[id,width,px,delta])
          visits.push([width,px,id,delta])
        }
        for(const el of await main.locator('a[href*=".zip"]').all()){
          const url=await el.evaluate(e=>e.href)
          check(url.startsWith(base),url)
          const label=await el.evaluate(e=>e.nextElementSibling?.innerText||'')
          check(label.includes(url.includes('inference-cpu-record')?'ZIP 175.8 KB':'ZIP 222.7 KB'),[url,label])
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
