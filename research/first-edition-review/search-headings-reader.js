async page=>{
  const {origin,targets,mode,work}=__CONFIG__
  const cases=[],errors=[]
  const event=(k,v)=>errors.push([k,String(v)])
  page.on('pageerror',e=>event('page',e.message))
  page.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))event('console',m.text())})
  page.on('response',r=>{if(r.status()>=400)event('http',r.url())})
  await page.emulateMedia({reducedMotion:'reduce'})
  for(const width of [320,1440]){
    await page.setViewportSize({width,height:930})
    await page.goto(origin+'/llm-from-zero/zh-cn/')
    await page.waitForFunction(()=>document.querySelector('#app')?.__vue_app__)
    for(const [i,{query,target,title,math}] of targets.entries()){
      const anchor=target.split('#')[1]
      await page.getByRole('button',{name:'搜索教程',exact:true}).click()
      const panel=page.locator('.VPLocalSearchBox')
      const box=panel.locator('input[type=search]')
      await box.fill(query)
      await page.waitForFunction(({q,title})=>{
        const el=document.querySelector('.VPLocalSearchBox')
        const input=el?.querySelector('input[type=search]')
        const first=el?.querySelector('a.result .title.main .text')
        return input?.value===q && first?.textContent.trim()===title
      },{q:query,title},{timeout:8000}).catch(()=>{})
      const first=panel.locator('a.result').first()
      if(!await first.count()) throw Error('No results: '+query)
      const result=await first.evaluate(el=>({
        target:decodeURI(el.pathname+el.hash),
        text:el.querySelector('.title.main .text')?.textContent.trim(),
        label:el.getAttribute('aria-label'),
        path:[...el.querySelectorAll('.title .text')].map(x=>x.textContent.trim()).join(' > '),
        width:document.documentElement.scrollWidth-innerWidth
      }))
      if(result.target!==target)throw Error(JSON.stringify({query,result,target}))
      if(i===19||i===7||i===0){
        await page.evaluate(()=>document.fonts.ready.then(()=>true))
        await page.waitForTimeout(220)
        await page.screenshot({path:work+'/'+mode+'-'+width+'-'+i+'-search.png'})
      }
      await first.press('Enter')
      await page.waitForURL(url=>decodeURI(url.pathname+url.hash)===target)
      await page.waitForFunction(id=>{
        const h=document.getElementById(id)
        if(!h?.matches('main h2, main h3') || h!==document.activeElement)return false
        const r=h.getBoundingClientRect()
        return r.top>=0&&r.bottom<=innerHeight
      },anchor,{timeout:8000})
      await page.evaluate(()=>document.fonts.ready.then(()=>true))
      await page.waitForTimeout(140)
      const state=await page.evaluate(id=>{
        const h=document.getElementById(id),r=h.getBoundingClientRect()
        const visible=r.top>=0&&r.bottom<=innerHeight&&h.contains(document.elementFromPoint(r.left+9,r.top+r.height/2))
        const link=[...document.querySelectorAll('.VPDocAsideOutline a.outline-link')].find(e=>decodeURIComponent(e.hash)==='#'+id)
        return {visible,focused:h===document.activeElement,overflow:document.documentElement.scrollWidth-innerWidth,
          permalink:h.querySelector('.header-anchor')?.getAttribute('aria-label'),
          heading:h.innerText.trim().replace(/\u200b/g,''),
          outline:link?.textContent.trim()??null,
          aliases:[...h.querySelectorAll('[hidden][aria-hidden=true]')].map(t=>[t.textContent,t.getClientRects().length]),
          math:h.querySelectorAll('.katex').length, mathml:h.querySelectorAll('math').length,
          bad:h.querySelectorAll('.katex-error').length}
      },anchor)
      if(i===19||i===7)await page.screenshot({path:work+'/'+mode+'-'+width+'-'+i+'-page.png'})
      cases.push({width,i,query,result,state})
    }
  }
  return {cases,errors}
}
