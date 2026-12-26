async page=>{
  const cfg=__CONFIG__
  const screens=[],errors=[]
  const setup=page.getByRole('button',{name:'阅读设置',exact:true})
  const panel=page.locator('main .animal-lab')
  page.on('pageerror',e=>errors.push(e.message.slice(0,160)))
  page.on('console',e=>{if(e.type()==='error'||/hydration.*mismatch/i.test(e.text()))errors.push(e.text().slice(0,120))})
  await page.setViewportSize({width:320,height:960})
  await page.goto(cfg.url,{waitUntil:'domcontentloaded'})
  await setup.waitFor()
  await panel.waitFor()
  await page.evaluate(()=>document.fonts.ready.then(()=>true))
  for(const size of [17,22]){
    if(size===22){
      await setup.click()
      await page.getByRole('slider',{name:/字号/}).press('End')
      await setup.click()
    }
    await page.waitForFunction(n=>getComputedStyle(document.querySelector('.vp-doc p')).fontSize===n+'px',size)
    for(const width of [320,360,390,480,760,768,960,1024,1280,1440]){
      await page.setViewportSize({width,height:960})
      await panel.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
      for(const mode of [0,1,2]){
        await panel.locator('.choices label').nth(mode).click()
        await panel.locator('.presets button').last().click()
        const result=await panel.evaluate(el=>{
          const boxes=[...el.querySelectorAll('.metrics span,.metrics strong')]
          // A correct scrollWidth alone cannot detect a number silently wrapping onto three lines.
          const lines=boxes.map(n=>{
            const region=document.createRange()
            region.selectNodeContents(n)
            return new Set(Array.from(region.getClientRects(),r=>Math.round(r.top))).size
          })
          const sizes=[...el.querySelectorAll('.ids')].map(row=>{
            const byRow=new Map()
            for(const part of row.children){
              const y=Math.round(part.getBoundingClientRect().top)
              byRow.set(y,(byRow.get(y)||0)+1)
            }
            return [...byRow.values()]
          })
          const viewport=document.documentElement.clientWidth
          const outside=[el,...boxes,...el.querySelectorAll('.ids,.ids span,.result,.metrics,.sample,.choices label,.knobs label,button')].map(n=>{
            const x=n.getBoundingClientRect()
            return Math.max(0,n.scrollWidth-n.clientWidth,x.right-viewport,-x.left)
          })
          return {lines,sizes,overflow:Math.ceil(Math.max(...outside)),page:document.documentElement.scrollWidth-viewport,
            current:[...el.querySelectorAll('input[type=radio]')].findIndex(r=>r.checked),
            metrics:[...el.querySelectorAll('.metrics strong')].map(b=>b.textContent)}
        })
        if(result.current!==mode||result.metrics.join('/')!==(mode===2?'100%/0.000':'50%/正无穷'))throw Error(JSON.stringify(result))
        screens.push([size,width,mode,result.lines,result.sizes,result.overflow,result.page])
      }
    }
  }
  return {screens,errors}
}
