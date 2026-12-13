async page=>{
  const {origin,plan,mode}=__CONFIG__
  const errors=[],results=[]
  page.on('pageerror',e=>errors.push(e.message))
  page.on('response',res=>{if(res.status()>=400)errors.push([res.status(),res.url()])})
  page.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text().slice(0,170))})
  for(const width of [320,1280]){
    await page.setViewportSize({width,height:890})
    await page.emulateMedia({colorScheme:width===320?'dark':'light',reducedMotion:'reduce'})
    for(const query of [plan.query,'shop-count-v1.zip','两个安装文件同名']){
      await page.goto(origin+'/llm-from-zero/zh-cn/labs/reservation-translation',{waitUntil:'domcontentloaded'})
      await page.waitForFunction(()=>document.querySelector('#app')?.__vue_app__)
      await page.getByRole('button',{name:'搜索教程',exact:true}).click()
      const panel=page.locator('.VPLocalSearchBox')
      await panel.locator('input[type=search]').fill(query)
      const hit=panel.locator('a.result[href$="#lab-package-notices"]').first()
      await hit.waitFor({timeout:12000})
      const items=await panel.locator('a.result').evaluateAll(links=>links.map(a=>a.pathname+a.hash))
      const href=await hit.getAttribute('href')
      if(!href.endsWith(plan.target)||!items.includes(plan.target))throw Error(JSON.stringify({query,items}))
      const rank=items.indexOf(plan.target)+1
      await hit.click()
      await page.waitForURL(origin+plan.target,{timeout:8000})
      await page.waitForFunction(()=>{
        const h=document.querySelector('main #lab-package-notices')
        const y=h?.getBoundingClientRect().top
        return y>20&&y<innerHeight-20
      })
      if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1))throw Error('overflow')
      results.push({width,query,rank,href})
    }
  }
  return {mode,results,errors}
}
