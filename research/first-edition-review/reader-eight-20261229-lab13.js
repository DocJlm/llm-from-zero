async page=>{
  const { base,folder }=__CONFIG__
  const errors=[],checks=[],screens=[]
  const need=(ok,x)=>{ if(!ok) throw Error(JSON.stringify(x).slice(0,500)) }
  const tag='read-regression-log'
  for(const width of [320,1280]){
    const touch=width===320
    const context=await page.context().browser().newContext({viewport:{width,height:915},hasTouch:touch,
      locale:'zh-CN',reducedMotion:'reduce',colorScheme:touch?'dark':'light'})
    try{
      const p=await context.newPage()
      p.setDefaultTimeout(15000)
      p.on('pageerror',e=>errors.push(e.message.slice(0,100)))
      p.on('response',r=>{ if(r.status()>=400) errors.push(r.status()) })
      p.on('console',m=>{ if(m.type()==='error'||/hydration.*mismatch/i.test(m.text())) errors.push(m.text().slice(0,140)) })
      const url=base+'zh-cn/course/04-neural-networks/training-step#'+tag
      const response=await p.goto(base+'zh-cn/labs/',{waitUntil:'networkidle'})
      need(response.ok(),response.status())
      const main=p.locator('main')
      await main.locator('#filter-lab').fill('Lab 13')
      const item=main.locator('a[data-lab="13"]')
      await item.waitFor()
      need(await item.evaluate(e=>e.href)===url,await item.innerText())
      need(await main.locator('a[data-lab]:visible').count()===1,'filter count')
      if(touch) await item.tap()
      else await item.press('Enter')
      await p.waitForURL(url)
      const target=p.locator('main #'+tag)
      await target.waitFor()
      await p.waitForTimeout(3200)
      const top=await target.evaluate(e=>e.getBoundingClientRect().top)
      const title=await p.locator('.reading-progress').first().getAttribute('title')
      const heading=(await target.innerText()).replaceAll('\u200b','').trim()
      const overflow=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
      checks.push({width,heading,top,overflow,title})
      need(top>=95&&top<128.5&&overflow<=1&&heading.includes('重复一百次')&&title.includes('重复一百次'),checks)
      const name='lab13-'+width+'.png'
      await p.screenshot({path:folder+'/'+name,animations:'disabled'})
      screens.push(name)
    }finally{ await context.close() }
  }
  return {errors,checks,screens}
}
