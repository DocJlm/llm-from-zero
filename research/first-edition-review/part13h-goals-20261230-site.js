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
          const box=main.locator('.draft-mass')
          for(const [k,r] of Object.entries(cases.variants)){
            const [i,w,j]=k.split('-').map(Number)
            if(!w&&!j)await press(box.locator('.scenarios button').nth(i))
            if(!j)await press(box.locator('.rules button').nth(w))
            await press(box.locator('.choices button').nth(j))
            const got=await box.evaluate(el=>[
              Array.from(el.querySelectorAll('[aria-pressed=true]'),x=>x.textContent.trim()),
              Array.from(el.querySelectorAll('.rate span'),x=>x.innerText),
              Array.from(el.querySelectorAll('.choices button'),x=>Array.from(x.querySelectorAll('b'),n=>n.innerText)),
              el.querySelector('.result strong').textContent,Array.from(el.querySelectorAll('.result b'),v=>v.textContent),
              el.querySelector('.none')?.textContent||'',el.querySelector('.verdict').textContent])
            const want=[[['原例','两者相同','只提 D'][i],w?'重抽目标':'按缺口补',r.rows[j].join('')],
               ['共接受 '+r.accepted,'共拒绝 '+r.rejected],r.rows,'最终返回 '+'ABCD'[j],
               [r.kept,...(r.conditional===null?[]:[r.conditional,...r.from]),r.rows[j][3]],
               r.conditional===null?'没有拒绝，不用重抽。':'',r.matches?'四项都与目标相符。':'合计仍为 1，有些词符的概率变了。']
            check(JSON.stringify(got)===JSON.stringify(want),[k,got,want])
            check(await box.evaluate(el=>Array.from(el.querySelectorAll('button,.parts span,.choices b,.kv')).every(t=>t.scrollWidth<=t.clientWidth+1)),[width,px,k])
            record(k,got)
            if(k===(px===17?'0-0-2':'0-1-1'))await capture(box,'mass'+px)
          }
          const delta=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
          check(delta<=1,[id,width,px,delta])
          visits.push([width,px,id,delta])
        }
        for(const el of await main.locator('a[href*=".zip"]').all()){
          const url=await el.evaluate(e=>e.href)
          check(url.startsWith(base),url)
          const label=await el.evaluate(e=>e.nextElementSibling?.innerText||'')
          check(label.includes('222.7 KB'),[url,label])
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
