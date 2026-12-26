async page=>{
  const {root,items,width,direction}=__CONFIG__
  const errors=[],steps=[]
  const forward=direction==='next'
  const origin=root+(forward?'course/':'models/')
  page.on('pageerror',e=>errors.push({at:page.url(),error:e.message}))
  page.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push({at:page.url(),message:m.text()})})
  page.on('response',r=>{if(r.status()>=400)errors.push({at:page.url(),src:r.url(),code:r.status()})})
  const check=(ok,info)=>{if(!ok)throw Error(JSON.stringify({at:page.url(),info}))}
  await page.setViewportSize({width,height:width<768?780:920})
  await page.emulateMedia({reducedMotion:'reduce'})
  await page.goto(origin)
  await page.locator('main h1').first().waitFor()
  await page.waitForTimeout(850)
  const since=await page.evaluate(()=>performance.timeOrigin)
  const advance=async (p,n)=>{
    const a=page.locator('a.pager-link.'+direction)
    await a.waitFor({timeout:4000})
    check(await a.evaluate(el=>el.href)===p,[p,await a.getAttribute('href')])
    if(n%2===0) await a.press('Enter')
    else await a.click()
    await page.waitForURL(p,{timeout:10000})
  }
  const rows=forward?items:[...items].reverse()
  for(const [n,row] of rows.entries()){
    const target=root+row.slug
    await advance(target,n)
    await page.waitForFunction(v=>{
      const a=document.querySelector('a.pager-link.prev'),b=document.querySelector('a.pager-link.next')
      return a?.href===v.prev&&b?.href===v.next&&document.querySelector('main .vp-doc h1')
    },row,{timeout:9000})
    await page.evaluate(()=>document.fonts.ready.then(()=>true))
    if(row.order===802)await page.locator('main .parallel-cards').waitFor()
    const expected={
      1612:{'.diffusion-lab':7,'.cifar-chains details':1,'.denoise-lab canvas[data-job]':1,'.denoise-lab details.scores':1},
      1613:{'.latent-lab':6,'.first-reconstruction details':1,'.conditional-ddim details':1,
            '.denoising-diagnostics img':1,'.denoising-repeats table':1,'.conditional-ddim img':1,'.ddim-steps img':1},
      1614:{'.dit-lab':6,'.dit-probe details':1,'.dit-resume select':1},
      1615:{'.flow-lab .raw-record':6,'.flow-cancel':1,'.flow-points':1}
    }[row.order]
    if(expected)await page.waitForFunction(selectors=>Object.entries(selectors).every(([key,count])=>
      document.querySelectorAll('main '+key).length>=count),expected,{timeout:18000})
    if(row.order===1511){
      const ex=page.locator('main details').filter({hasText:'结果按 B、C 排好了'})
      await ex.locator('summary').press('Enter')
      check(await ex.evaluate(e=>e.open&&e.innerText.includes('asyncio.gather')),'answer at 1511')
      await ex.locator('summary').press('Space')
      check(await ex.evaluate(e=>!e.open),'summary not closed')
    }
    await page.waitForTimeout(155)
    const result=await page.evaluate(async()=>{
      const body=document.querySelector('main .vp-doc')
      const pictures=[...body.querySelectorAll('img')].filter(i=>i.getAttribute('src'))
      const failed=[]
      for(const img of pictures){
        try{if(!img.complete)img.loading='eager'
          await img.decode()
          if(!img.naturalWidth)failed.push(img.getAttribute('src'))
        }catch{failed.push(img.getAttribute('src'))}
      }
      const math=body.querySelectorAll('.katex').length
      const formulaErrors=body.querySelectorAll('.katex-error').length
      const wide=[...body.querySelectorAll('.katex-display')].filter(el=>el.scrollWidth>el.clientWidth+1)
      let reached=0
      const clipped=wide.filter(node=>{
        for(let p=node;p&&p!==body;p=p.parentElement){
          if(['auto','scroll'].includes(getComputedStyle(p).overflowX)&&p.scrollWidth>p.clientWidth+1){
            const before=p.scrollLeft
            p.scrollTo({left:p.scrollWidth,behavior:'instant'})
            const ok=p.scrollLeft>=p.scrollWidth-p.clientWidth-1
            p.scrollTo({left:before,behavior:'instant'})
            if(ok)reached++
            return !ok
          }
        }
        return true
      })
      return {since:performance.timeOrigin,overflow:document.documentElement.scrollWidth-innerWidth,
        title:body.querySelector('h1').innerText.trim(),images:pictures.length,failed,
        math,display:body.querySelectorAll('.katex-display').length,formulaErrors,
        reached,wide:wide.length,clipped:clipped.map(el=>el.querySelector('annotation')?.textContent.slice(0,100)),
        answers:body.querySelectorAll('details').length}
    })
    check(result.since===since,[n,'full reload'])
    delete result.since
    steps.push({order:row.order,...result})
  }
  await advance(root+(forward?'models/':'course/'),items.length)
  await page.locator('main h1').first().waitFor()
  await page.waitForTimeout(400)
  check(await page.evaluate(()=>performance.timeOrigin)===since,'end')
  return {width,direction,steps,errors,end:page.url()}
}
