async page=>{
  const cfg=__CONFIG__, base=cfg.base
  const main=page.locator('main')
  const check=(v,why)=>{if(!v)throw Error(JSON.stringify(why))}
  const visits=[],errors=[],icons=[]
  page.on('pageerror',e=>errors.push(e.message.slice(0,160)))
  page.on('response',r=>{
    if(r.status()<400)return
    if(r.url()===new URL('/favicon.ico',base).href && r.status()===404)icons.push(404)
    else errors.push([r.status(),r.url().split('?')[0]])
  })
  page.on('console',msg=>{
    if(msg.type()!=='error'&&!/hydration.*mismatch/i.test(msg.text()))return
    if(msg.location().url!==new URL('/favicon.ico',base).href)errors.push(msg.text().slice(0,120))
  })
  const destination=new URL(cfg.target,base).href
  const heading=main.locator('#same-paper-two-rates')
  const summary=main.locator('summary').filter({hasText:'核对两行题号'})
  const setup=page.getByRole('button',{name:'阅读设置',exact:true})
  for(const width of [320,1440]){
    await page.setViewportSize({width,height:960})
    await page.emulateMedia({colorScheme:width===320?'dark':'light',reducedMotion:'reduce'})
    await page.goto('about:blank')
    const response=await page.goto(base+'zh-cn/resources/',{waitUntil:'domcontentloaded'})
    check(response.ok(),response.status())
    await setup.waitFor()
    await page.getByRole('button',{name:'搜索教程',exact:true}).click()
    const search=page.locator('.VPLocalSearchBox')
    await search.locator('input[type=search]').fill(cfg.query)
    await page.waitForFunction(url=>document.querySelector('.VPLocalSearchBox a.result')?.href===url,
      destination,{timeout:20000})
    await search.locator('a.result').first().click()
    await page.waitForURL(destination,{timeout:20000})
    await page.waitForFunction(()=>{
      const y=document.getElementById('same-paper-two-rates')?.getBoundingClientRect().top
      return y>=18&&y<innerHeight-20
    },null,{timeout:25000})
    await page.evaluate(()=>document.fonts.ready.then(()=>true))
    const dark=await page.evaluate(()=>document.documentElement.classList.contains('dark'))
    const row={width,dark,layouts:[]}
    check(dark===(width===320),row)
    check(await heading.count()===1&&await main.locator('.katex-error').count()===0,'heading or formula')
    check(await summary.count()===1,'expected one answer')
    const detail=main.locator('details').filter({has:page.locator('summary',{hasText:'核对两行题号'})})
    check(!await detail.evaluate(n=>n.open),'unexpected open answer')
    for(const size of [17,22]){
      if(size===22){
        await setup.click()
        await page.getByRole('slider',{name:/字号/}).press('End')
        await setup.click()
      }
      await page.waitForFunction(size=>getComputedStyle(document.querySelector('.vp-doc p')).fontSize===size+'px',size)
      if(size===17)await summary.press('Enter')
      else await summary.click()
      await detail.locator('li').first().waitFor()
      const answer=await detail.innerText()
      check(Object.values(cfg.groups).every(x=>answer.includes(x.join('、'))),answer.slice(0,150))
      check(['60%','3/12','25%','2.4'].every(s=>answer.includes(s)),answer.slice(0,150))
      const layout=await heading.evaluate(h=>{
        const view=document.documentElement.clientWidth
        let max=0,count=0,code=false
        for(let e=h;e&&!/^H[23]$/.test(e===h?'':e.tagName);e=e.nextElementSibling){
          count++
          if(e.textContent.includes('grades.json'))code=true
          const box=e.getBoundingClientRect()
          max=Math.max(max,e.scrollWidth-e.clientWidth,box.right-view,-box.left)
        }
        return {max:Math.ceil(max),count,code,pageExcess:document.documentElement.scrollWidth-view}
      })
      check(layout.max<=1&&layout.pageExcess<=1&&layout.count>=5&&layout.code,layout)
      await summary.evaluate(n=>window.scrollBy({top:n.getBoundingClientRect().top-112,behavior:'instant'}))
      const shot='paper-'+width+'-'+size+'.png'
      await page.screenshot({path:cfg.out+'/'+shot,animations:'disabled'})
      row.layouts.push({size,shot,...layout})
      await summary.press('Enter')
      check(!await detail.evaluate(n=>n.open),'cannot close')
    }
    const hrefs=await main.locator('a').evaluateAll(a=>a.map(x=>x.href))
    const url=new URL(cfg.package,base).href
    check(hrefs.includes(url),'package link')
    row.download=await page.evaluate(async url=>{
      const r=await fetch(url)
      if(!r.ok)throw Error('download '+r.status)
      const digest=await crypto.subtle.digest('SHA-256',await r.arrayBuffer())
      return Array.from(new Uint8Array(digest),n=>n.toString(16).padStart(2,'0')).join('')
    },url)
    await setup.click()
    await page.getByRole('button',{name:'恢复默认',exact:true}).click()
    await page.keyboard.press('Escape')
    visits.push(row)
  }
  return {visits,errors,icons}
}
