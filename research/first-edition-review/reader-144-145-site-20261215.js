async page => {
  const {base,work,programs}=__CONFIG__
  const errors=[], visits=[], rootIcon=[]
  const need=(value,msg)=>{if(!value)throw Error(JSON.stringify(msg))}
  page.on('pageerror',e=>errors.push(e.message.slice(0,150)))
  page.on('console',m=>{
    if(m.type()!=='error'&&!/hydration.*mismatch/i.test(m.text()))return
    const u=m.location().url
    if(u===new URL('/favicon.ico',base).href && m.text().includes('404'))rootIcon.push([u,404])
    else errors.push([u,m.text().slice(0,200)])
  })
  page.on('response',r=>{if(r.status()>=400)errors.push([r.status(),r.url().split('?')[0]])})
  const main=page.locator('main')
  const first=base+'proof-population#pause-after-one-round'
  const second=base+'expert-cache#training-recovery'
  async function arrived(url){
    await page.waitForURL(url,{timeout:30000})
    const id=url.split('#')[1]
    await page.waitForFunction(id=>{
      const y=document.getElementById(id)?.getBoundingClientRect().top
      return y>=30 && y<innerHeight-30
    },id,{timeout:35000})
    await page.evaluate(()=>document.fonts.ready.then(()=>true))
    need(await main.locator('.katex').count()>0 && !await main.locator('.katex-error').count(),'math')
    return await page.locator('#'+id).evaluate(el=>Math.round(el.getBoundingClientRect().top))
  }
  async function exercise(n,part){
    const blocks=main.locator('pre code')
    const shown=(await blocks.allTextContents()).flatMap(t=>t.split('\n')).filter(t=>t.startsWith('python -B '))
    const goal=programs[n]
    need(JSON.stringify(shown)===JSON.stringify(goal),[n,shown.length,goal.length,shown.find((c,i)=>c!==goal[i])])
    const longest=goal.reduce((a,b)=>a.length>b.length?a:b)
    const block=blocks.filter({hasText:longest})
    await block.scrollIntoViewIfNeeded()
    const measured=await block.evaluate(el=>{
      const pre=el.closest('pre')
      const right=pre.scrollWidth-pre.clientWidth
      const style=getComputedStyle(pre).overflowX
      pre.scrollLeft=right
      const moved=pre.scrollLeft
      pre.scrollLeft=0
      const gap=document.documentElement.scrollWidth-document.documentElement.clientWidth
      return {right,moved,style,gap}
    })
    need(measured.gap<=1 && (measured.right<=1 || (['auto','scroll'].includes(measured.style) &&
       Math.abs(measured.right-measured.moved)<=1)),measured)
    const prompt=n?'为什么恢复记录里同时出现 6 和 4？':'暂停时有 36 次请求'
    const card=main.locator('details.check-question').filter({has:page.locator('summary',{hasText:prompt})})
    const head=card.locator('summary')
    await head.click()
    await card.locator('p').first().waitFor()
    const text=await card.innerText()
    need(n?text.includes('12 次更新') && text.includes('等于 17'):text.includes('新增 30 次'),'expanded answer')
    need(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'overflow expanded')
    const shot='guide-'+n+'-'+part.width+'.png'
    const target=n?card.locator('table'):card.locator('p').first()
    await target.evaluate(el=>window.scrollBy({top:el.getBoundingClientRect().top-170,behavior:'instant'}))
    await page.screenshot({path:work+'/'+shot,animations:'disabled'})
    part.shots.push(shot)
    const table=n?await target.evaluate(table=>{
      const cols=[...table.querySelectorAll('tr')].map(r=>[...r.cells].map(x=>x.innerText))
      const right=table.scrollWidth-table.clientWidth
      table.scrollLeft=right
      const moved=table.scrollLeft
      table.scrollLeft=0
      return {cols,right,moved}
    }):null
    if(n){
      need(JSON.stringify(table.cols.slice(1).map(r=>r.slice(1)))==='[["6","6"],["2","2"],["6","4"]]',table)
      need(table.right<=1,table)
      const settings=page.getByRole('button',{name:'阅读设置',exact:true})
      await settings.click()
      await page.locator('#reading-preferences input[type=range]').first().press('End')
      await settings.click()
      await page.waitForFunction(()=>getComputedStyle(document.querySelector('main .compact-numbers p')).fontSize==='22px')
      table.large=await target.evaluate(el=>{
        const rect=el.getBoundingClientRect()
        return {left:rect.left,right:rect.right,viewport:innerWidth,excess:el.scrollWidth-el.clientWidth,
                widest:Math.max(...[...el.querySelectorAll('td,th')].map(c=>c.scrollWidth-c.clientWidth))}
      })
      need(table.large.left>=0 && table.large.right<=part.width+1 && table.large.excess<=1 && table.large.widest<=1,table)
      await target.evaluate(el=>window.scrollBy({top:el.getBoundingClientRect().top-200,behavior:'instant'}))
      const large='guide-large-'+part.width+'.png'
      await page.screenshot({path:work+'/'+large,animations:'disabled'})
      part.shots.push(large)
      await settings.click()
      await page.getByRole('button',{name:'恢复默认',exact:true}).click()
      await settings.click()
    }
    part.exercises.push({commands:shown.length,measured,table})
    const next=n?first:second
    const link=n?'Lab144 暂停后的请求数':'Lab145 对照步数和本次新增更新'
    const anchor=main.getByRole('link',{name:link,exact:true})
    need(await anchor.evaluate(a=>a.href)===next,link)
    await anchor.click()
    part.positions.push(await arrived(next))
  }
  for(const width of [320,1280]){
    await page.setViewportSize({width,height:920})
    await page.emulateMedia({colorScheme:width===320?'dark':'light',reducedMotion:'reduce'})
    await page.goto('about:blank')
    const r=await page.goto(first,{waitUntil:'domcontentloaded',timeout:85000})
    need(r.ok(),r.status())
    const part={width,positions:[await arrived(first)],exercises:[],shots:[]}
    part.dark=await page.evaluate(()=>document.documentElement.classList.contains('dark'))
    await exercise(0,part)
    await exercise(1,part)
    visits.push(part)
  }
  const icon=await page.locator('link[rel=icon]').first().evaluate(el=>el.href)
  need(icon===new URL('/llm-from-zero/favicon.svg',base).href,icon)
  const status=await page.evaluate(async url=>(await fetch(url)).status,icon)
  need(status===200,status)
  return {visits,errors,rootIcon,siteIcon:status}
}
