async page => {
  const {base,work,targets,examples,zip}=__CONFIG__
  const main=page.locator('main')
  const need=(ok,info)=>{if(!ok)throw Error(JSON.stringify(info))}
  const visits=[],errors=[],icons=[]
  page.on('console',msg=>{
    if(msg.type()!=='error' && !/hydration.*mismatch/i.test(msg.text()))return
    if(msg.location().url===new URL('/favicon.ico',base).href && msg.text().includes('404'))icons.push(404)
    else errors.push(msg.text().slice(0,132))
  })
  page.on('response',r=>{if(r.status()>=400 && r.url()!==new URL('/favicon.ico',base).href)
    errors.push([r.status(),r.url().split('?')[0]])})
  page.on('pageerror',e=>errors.push(e.message.slice(0,150)))
  async function arrive(url){
    await page.waitForURL(url,{timeout:20000})
    const id=new URL(url).hash.slice(1)
    await page.waitForFunction(key=>{
      const top=document.getElementById(key)?.getBoundingClientRect().top
      return top>=20 && top<innerHeight-40
    },id,{timeout:25000})
    await page.evaluate(()=>document.fonts.ready.then(()=>true))
    need(!await main.locator('.katex-error').count(),id)
    return Math.round(await main.locator('#'+id).evaluate(e=>e.getBoundingClientRect().top))
  }
  async function lookup(i){
    await page.getByRole('button',{name:'搜索教程',exact:true}).click()
    const panel=page.locator('.VPLocalSearchBox')
    await panel.locator('input[type=search]').fill(targets[i].query)
    const url=new URL(targets[i].top[0],base).href
    await page.waitForFunction(u=>document.querySelector('.VPLocalSearchBox a.result')?.href===u,url,{timeout:20000})
    await panel.locator('a.result').first().click()
    return await arrive(url)
  }
  async function inspect(i,size,row){
    const expected=examples[i]
    const detail=main.locator('details').filter({has:page.locator('summary',{hasText:expected.question})})
    const summary=detail.locator('summary')
    if(!await detail.evaluate(el=>el.open))await summary.press('Enter')
    await detail.locator('p').first().waitFor()
    const answer=await detail.innerText()
    need(expected.checks.every(s=>answer.includes(s)),[i,answer.slice(0,180)])
    const texts=(await main.locator('pre code').allTextContents()).map(s=>s.trimEnd())
    for(const [n,program] of expected.code.entries()){
      need(texts.filter(s=>s===program.trimEnd()).length===1,['displayed code',i,n])
    }
    const layout=await page.evaluate(id=>{
      const h=document.getElementById(id)
      const group=[h]
      for(let el=h.nextElementSibling;el&&!/^H[123]$/.test(el.tagName);el=el.nextElementSibling)group.push(el)
      const all=group.flatMap(el=>[el,...el.querySelectorAll('p,summary,pre')])
      const view=document.documentElement.clientWidth
      const excess=Math.max(...all.filter(e=>e.tagName!=='PRE').map(el=>el.scrollWidth-el.clientWidth))
      const code=all.filter(el=>el.tagName==='PRE').map(el=>{
        const alone=el.scrollWidth-el.clientWidth
        const overflow=getComputedStyle(el).overflowX
        const saved=el.scrollLeft
        el.scrollLeft=el.scrollWidth
        const end=Math.round(el.scrollLeft)
        el.scrollLeft=saved
        return {alone,overflow,end}
      })
      return {view,pageExcess:document.documentElement.scrollWidth-view,excess,code,
        font:getComputedStyle(document.querySelector('.vp-doc p')).fontSize}
    },expected.id)
    need(layout.pageExcess<=1 && layout.excess<=1 && layout.code.length===2,layout)
    need(layout.code.every(r=>r.alone<=1||(['auto','scroll'].includes(r.overflow)&&r.end>=r.alone-1)),layout)
    need(layout.font===size+'px',layout)
    row.layouts.push({id:expected.id,size,layout})
    if(i===1){
      const hrefs=await main.locator('a').evaluateAll(a=>a.map(el=>el.href))
      need(hrefs.includes(new URL(zip,base).href),hrefs.filter(h=>h.endsWith('.zip')))
    }
    await summary.evaluate(el=>window.scrollBy({top:el.getBoundingClientRect().top-120,behavior:'instant'}))
    const shot='exercise-'+row.width+'-'+size+'-'+i+'.png'
    await page.screenshot({path:work+'/'+shot,animations:'disabled'})
    row.shots.push(shot)
  }
  for(const width of [320,1440]){
    await page.setViewportSize({width,height:960})
    await page.emulateMedia({colorScheme:width===320?'dark':'light',reducedMotion:'reduce'})
    await page.goto('about:blank')
    const response=await page.goto(base+'zh-cn/resources/',{waitUntil:'domcontentloaded'})
    need(response.ok(),response.status())
    const setup=page.getByRole('button',{name:'阅读设置',exact:true})
    await setup.waitFor()
    const row={width,dark:await page.evaluate(()=>document.documentElement.classList.contains('dark')),
      positions:[],layouts:[],shots:[]}
    const link=async i=>{
      const url=new URL(targets[i].top[0],base).href
      const next=main.locator('a[href$="#'+examples[i].id+'"]')
      need(await next.evaluate(a=>a.href)===url,url)
      await next.click()
      return await arrive(url)
    }
    row.positions.push(await lookup(0))
    await inspect(0,17,row)
    row.positions.push(await link(1))
    await inspect(1,17,row)
    row.positions.push(await link(0))
    await setup.click()
    await page.getByRole('slider',{name:/字号/}).press('End')
    await setup.click()
    await page.waitForFunction(()=>getComputedStyle(document.querySelector('.vp-doc p')).fontSize==='22px')
    await inspect(0,22,row)
    row.positions.push(await lookup(1))
    await inspect(1,22,row)
    await setup.click()
    await page.getByRole('button',{name:'恢复默认',exact:true}).click()
    await page.keyboard.press('Escape')
    visits.push(row)
  }
  return {visits,errors,icons}
}
