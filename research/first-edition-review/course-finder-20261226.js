async page=>{
  const {base,out,courses,sections}=__DATA__
  const errors=[],screens=[],walks=[],others=[]
  const check=(v,x)=>{if(!v)throw Error(JSON.stringify(x))}
  const compare=(a,b)=>check(JSON.stringify(a)===JSON.stringify(b),{got:a,want:b})
  const verifyPage=p=>{
    p.setDefaultTimeout(14000)
    p.on('pageerror',e=>errors.push(String(e)))
    p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text().slice(0,190))})
    p.on('response',r=>{if(r.status()>=400)errors.push([r.status(),r.url()])})
  }
  for(const width of [320,390,768,1024,1280]){
    const ctx=await page.context().browser().newContext({viewport:{width,height:840},colorScheme:width===320?'dark':'light',reducedMotion:'reduce'})
    try{
      const p=await ctx.newPage()
      verifyPage(p)
      const index=base+'course/'
      await p.goto(index)
      const input=p.getByLabel('课号或关键词',{exact:true}),part=p.getByLabel('按编选课',{exact:true})
      const clear=p.getByRole('button',{name:'清除筛选',exact:true})
      const list=p.locator('.directory-chapter')
      const orders=()=>p.locator('.directory-chapter .lesson-number').evaluateAll(els=>els.map(e=>Number(e.textContent)))
      await input.waitFor()
      await p.waitForTimeout(450)
      const start=await p.evaluate(()=>performance.timeOrigin)
      const summary=p.locator('main summary').filter({hasText:'选课建议与研究路线'})
      await summary.press('Enter')
      compare(await p.locator('main details[open] a[href*="/17-independent-research/"]').count(),10)
      await summary.press('Space')
      compare(await p.locator('main details[open]').count(),0)
      const settings=p.getByRole('button',{name:'阅读设置',exact:true})
      await settings.click()
      await p.getByRole('slider',{name:/字号/}).press('End')
      await settings.click()
      await p.waitForFunction(()=>getComputedStyle(document.querySelector('.vp-doc p')).fontSize==='22px')
      await p.evaluate(()=>document.fonts.ready.then(()=>true))
      compare(await orders(),courses.map(c=>c.order))
      const selectNames=await part.locator('option').allInnerTexts()
      compare(selectNames.length,18)
      for(const [i,s] of sections.entries()){
        await part.selectOption({index:i+1})
        const found=await orders()
        compare(found,courses.filter(r=>r.part===s).map(r=>r.order))
        const stats=await p.evaluate(()=>{
          const box=document.querySelector('#course-section'),css=getComputedStyle(box)
          const probe=document.createElement('span')
          probe.style.cssText='position:fixed;left:-2000px;top:0;visibility:hidden;white-space:pre'
          probe.style.font=css.font
          probe.textContent=box.selectedOptions[0].textContent
          document.body.append(probe)
          const spare=box.clientWidth-parseFloat(css.paddingLeft)-parseFloat(css.paddingRight)-probe.getBoundingClientRect().width
          probe.remove()
          const rows=[...document.querySelectorAll('.directory-chapter')]
          const conflict=rows.filter(a=>a.firstElementChild.getBoundingClientRect().right>a.children[1].getBoundingClientRect().left)
          return {width:box.clientWidth,spare:Math.floor(spare),overflow:document.documentElement.scrollWidth-innerWidth,conflict:conflict.length}
        })
        check(stats.overflow<=1&&!stats.conflict&&stats.spare>=14,[width,s,stats])
        walks.push({width,part:i+1,lessons:found.length,...stats})
      }
      await part.selectOption({index:1})
      await input.fill('1511')
      compare(await orders(),[])
      check(await p.getByText('没有匹配的课程',{exact:true}).isVisible(),'no status')
      await clear.press('Enter')
      compare(await orders(),courses.map(c=>c.order))
      check(await input.evaluate(e=>document.activeElement===e),'focus')
      await input.fill('308')
      compare(await orders(),[308])
      await input.fill('第１５１１课 工具观察')
      compare(await orders(),[1511])
      await part.selectOption({index:15})
      compare(await orders(),[1511])
      await p.locator('.course-filter').evaluate(e=>e.scrollIntoView({block:'start',behavior:'instant'}))
      await p.evaluate(()=>window.scrollBy({top:-145,behavior:'instant'}))
      const file='filtered-'+width+'.png'
      await p.screenshot({path:out+'/'+file,animations:'disabled'})
      const row=courses.find(r=>r.order===1511)
      const link=base+row.slug
      compare(await list.evaluate(a=>a.href),link)
      await list.press('Enter')
      await p.waitForURL(link)
      await p.locator('#dispatch').waitFor()
      await p.goBack()
      await p.waitForURL(index)
      await input.waitFor()
      compare(await input.inputValue(),'第１５１１课 工具观察')
      compare(await part.inputValue(),sections[14])
      compare(await orders(),[1511])
      await clear.click()
      compare(await orders(),courses.map(c=>c.order))
      compare(await p.evaluate(()=>performance.timeOrigin),start)
      screens.push({width,file})
    }finally{await ctx.close()}
  }
  verifyPage(page)
  for (const pair of [[209,210],[1008,1009],[1213,1214]]){
    const [a,b]=pair.map(n=>courses.find(c=>c.order===n))
    await page.goto(base+a.slug)
    const target=page.locator('main .vp-doc a[href$="/'+b.slug.split('/').at(-1)+'"]')
    await target.waitFor()
    await target.press('Enter')
    await page.waitForURL(base+b.slug)
    await page.waitForFunction(text=>document.querySelector('main h1')?.innerText.includes(text),b.title)
  }
  for(const [slug,kind,n,q] of [['models','model',103,'Kimi'],['labs','lab',117,'六步校对'],['papers','paper',152,'arXiv:2304.01373']]){
    await page.goto(base+slug+'/')
    const find=page.locator('#filter-'+kind)
    await find.waitFor()
    await page.waitForTimeout(350)
    const matches=page.locator('a.directory-chapter')
    compare(await matches.count(),n)
    await find.fill(q)
    const hits=await matches.count()
    check(hits>0&&hits<n,[kind,hits])
    await find.fill('')
    compare(await matches.count(),n)
    others.push({kind,hits,n})
  }
  return {walks,screens,others,errors}
}
