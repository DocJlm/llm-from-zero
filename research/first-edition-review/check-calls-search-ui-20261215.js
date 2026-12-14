async page => {
  const {base,targets} = __CONFIG__
  const errors=[], visits=[]
  const need=(ok,why)=>{ if(!ok)throw Error(JSON.stringify(why)) }
  page.on('pageerror',e=>errors.push(e.message.slice(0,160)))
  page.on('console',m=>{
    if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text().slice(0,180))
  })
  page.on('response',r=>{ if(r.status()>=400)errors.push([r.status(),r.url()]) })
  const resources=()=>page.evaluate(()=>{
    const r=performance.getEntriesByType('resource')
    const index=r.filter(a=>a.name.includes('@localSearchIndexroot.'))
    const split=r.filter(a=>a.name.includes('/assets/search/')&&a.name.endsWith('.json'))
    return {index:index.map(a=>[a.name.split('/').pop(),a.decodedBodySize]),
      chunks:split.length,bytes:split.reduce((n,a)=>n+a.decodedBodySize,0)}
  })
  for(const width of [320,1280]){
    await page.setViewportSize({width,height:900})
    await page.emulateMedia({colorScheme:width===320?'dark':'light',reducedMotion:'reduce'})
    const page0=await page.goto(base+'zh-cn/course/02-computer-python/text-files-and-json',{waitUntil:'load'})
    need(page0.ok(),page0.status())
    await page.waitForFunction(()=>!!document.querySelector('#app')?.__vue_app__)
    const start=await resources()
    const actual=[]
    for (const i of [0,3,1,4,2]) {
      const {query,top}=targets[i]
      const target=top[0]
      const id=target.split('#')[1]
      await page.getByRole('button',{name:'搜索教程',exact:true}).click()
      const panel=page.locator('.VPLocalSearchBox')
      await panel.locator('input[type=search]').fill(query)
      const lead=panel.locator('a.result').first()
      await lead.waitFor({timeout:18000})
      const expected=new URL(target,base).href
      await page.waitForFunction(url=>document.querySelector('.VPLocalSearchBox a.result')?.href===url,expected,{timeout:16000})
      await lead.click()
      await page.waitForURL(expected,{timeout:12000})
      await page.waitForFunction(id=>{
        const y=document.getElementById(id)?.getBoundingClientRect().top
        return y>=20 && y<innerHeight-30
      },id,{timeout:12000})
      const title=i<3?'让第二条断言真的跑一次':'先数实际运行的记录'
      const el=page.locator('main details.check-question').filter({has:page.locator('summary',{hasText:title})})
      const link=el.locator('summary')
      await link.waitFor()
      const open=await el.evaluate(d=>d.open)
      if(!open)await link.click()
      await el.locator('p').first().waitFor()
      const visible=i===0?await page.locator('main #missing-test-call').innerText():await el.innerText()
      need(visible.replace(/[，？]/g,'').includes(query),[query,id])
      await link.press('Enter')
      need(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'overflow')
      actual.push({i,id,open})
    }
    visits.push({width,start,after:await resources(),actual})
  }
  return {errors,visits}
}
