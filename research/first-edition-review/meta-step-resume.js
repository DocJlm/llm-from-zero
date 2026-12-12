async page=>{
  const {root}=__CONFIG__
  const rows=[],errors=[],formulas=[]
  const cases=[['papers/maml','starting-price'],['labs/meta-step','second-pass']]
  const audit=(cond,msg)=>{if(!cond)throw Error(JSON.stringify(msg))}
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  page.on('response',r=>{if(r.status()>=400)errors.push([r.status(),r.url()])})
  await page.emulateMedia({reducedMotion:'reduce'})
  const ready=async()=>{
    await page.locator('main .vp-doc h1').waitFor()
    await page.evaluate(()=>document.fonts.ready.then(()=>true))
    await page.waitForTimeout(850)
  }
  const spot=async(id,aim=false)=>page.locator('main #'+id+' + p').evaluate((p,aim)=>{
    const r=p.getBoundingClientRect()
    if(aim)scrollBy({top:r.top+r.height*.4-128,behavior:'instant'})
    return {text:p.textContent.trim(),top:r.top,height:r.height,width:document.documentElement.scrollWidth-innerWidth}
  },aim)
  for (const [slug,id] of cases) {
    for(const [from,to] of [[320,1280],[1280,390]]){
      const url=root+'/'+slug,library=root+'/reading'
      await page.goto(library)
      await page.setViewportSize({width:from,height:850})
      await page.goto(url+'.html?via=course')
      await ready()
      if(from===320&&slug==='papers/maml'){
        for(const eq of await page.locator('main .katex-display').all()){
          const r=await eq.evaluate(el=>{
            el.scrollLeft=0
            const start=el.scrollLeft
            el.scrollLeft=el.scrollWidth
            const end=el.scrollLeft
            el.scrollLeft=0
            return {start,end,limit:el.scrollWidth-el.clientWidth,mode:getComputedStyle(el).overflowX,
                    page:document.documentElement.scrollWidth-innerWidth}
          })
          formulas.push(r)
        }
      }
      await page.getByRole('button',{name:'收藏本篇',exact:true}).press('Enter')
      await page.getByRole('button',{name:'已收藏',exact:true}).waitFor()
      await spot(id,true)
      await page.waitForTimeout(690)
      const before=await spot(id)
      const key='llm0-reading-bookmark:'+new URL(url).pathname
      const read=()=>page.evaluate(k=>JSON.parse(localStorage.getItem(k)),key)
      const first=await read()
      await page.goto(library)
      await page.setViewportSize({width:to,height:850})
      const saved=page.locator('main .saved-item')
      const recent=page.locator('main .reading-library ol a[href$="/'+slug+'"]')
      await saved.locator('a').press('Enter')
      await page.waitForURL(url)
      await ready()
      const after=await spot(id)
      const pressed=await page.locator('.reading-toolbar [aria-pressed]').getAttribute('aria-pressed')
      const fraction=(128-before.top)/before.height
      await page.goto(library)
      await saved.locator('button').press('Enter')
      await page.locator('.library-status').filter({hasText:'已移除收藏'}).waitFor()
      await page.reload()
      await recent.waitFor()
      const remaining=await saved.count()
      audit(remaining===0,'bookmark removal')
      const stored=await read()
      await recent.press('Enter')
      await page.waitForURL(url)
      await ready()
      const resumed=await spot(id)
      rows.push({slug,id,from,to,pressed,remaining,excerpt:before.text.slice(0,20),
        progress:[first.progress,stored.progress],tag:first.position?.tag, fraction,
        same:after.text===before.text&&resumed.text===before.text,
        offsets:[after,resumed].map(r=>Math.abs(r.top+fraction*r.height-128)),
        widths:[before.width,after.width,resumed.width]})
    }
  }
  return {rows,errors,formulas}
}
