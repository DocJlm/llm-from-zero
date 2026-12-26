async page=>{
  const {base,out,rows}=__CONFIG__
  const errors=[],pictures=[],cases=[],opened=[]
  const must=(v,d)=>{if(!v)throw Error(JSON.stringify(d))}
  const eq=(a,b)=>must(JSON.stringify(a)===JSON.stringify(b),[a,b])
  const watch=p=>{
    p.setDefaultTimeout(15000)
    p.on('pageerror',e=>errors.push(e.message))
    p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text().slice(0,180))})
    p.on('response',r=>{if(r.status()>=400)errors.push([r.url().slice(0,200),r.status()])})
  }
  const index=base+'zh-cn/labs/'
  for(const width of [320,390,1280]){
    const ctx=await page.context().browser().newContext({viewport:{width,height:width===320?710:860},
      colorScheme:width===320?'dark':'light',reducedMotion:'reduce'})
    try{
      const p=await ctx.newPage()
      watch(p)
      const search=p.locator('#filter-lab')
      const filter=p.locator('#lab-section')
      const clear=p.getByRole('button',{name:'清除筛选',exact:true})
      const links=p.locator('main a.directory-chapter')
      for(const [kind,path,n,q] of [['model','models',103,'Kimi'],['paper','papers',152,'arXiv:2304.01373'],['lab','labs',204,'六步校对']]){
        await p.goto(base+'zh-cn/'+path+'/')
        const field=p.locator('#filter-'+kind)
        await field.waitFor()
        await p.waitForTimeout(510)
        const settings=p.getByRole('button',{name:'阅读设置',exact:true})
        await settings.click()
        await p.getByRole('slider',{name:/字号/}).press('End')
        await settings.click()
        await p.waitForFunction(()=>getComputedStyle(document.querySelector('.vp-doc p')).fontSize==='22px')
        await p.evaluate(()=>document.fonts.ready.then(()=>window.scrollTo({top:0,behavior:'instant'})))
        eq(await links.count(),n)
        const metrics=await field.evaluate(e=>({bottom:Math.ceil(e.getBoundingClientRect().bottom),height:innerHeight,
          page:document.documentElement.scrollWidth-innerWidth,guide:document.querySelectorAll('.directory-guide details').length}))
        must(metrics.bottom<=metrics.height&&metrics.page<=1&&metrics.guide===4,[width,kind,metrics])
        const file=kind+'-'+width+'.png'
        await p.screenshot({path:out+'/'+file,animations:'disabled'})
        pictures.push({width,kind,file,...metrics})
        const summaries=p.locator('.directory-guide details summary')
        for(let i=0;i<4;++i){
          const button=summaries.nth(i)
          await button.press('Enter')
          must(await button.evaluate(e=>e.parentElement.open&&e.parentElement.querySelectorAll('a').length>0),'guide '+i)
          await button.press('Space')
        }
        await field.fill(q)
        const hits=await links.count()
        must(hits>0&&hits<n,[kind,hits])
        must(!await p.locator('.directory-guide').isVisible(),'unfiltered guide')
        await field.fill('')
        eq(await links.count(),n)
        cases.push({kind,width,q,hits,n})
      }
      const match=async row=>{
        await search.fill('Lab '+row.lab)
        await p.waitForFunction(num=>document.querySelectorAll('a.directory-chapter').length===1&&
          document.querySelector('a.directory-chapter')?.dataset.lab===String(num),row.lab)
        eq(decodeURIComponent(await links.evaluate(a=>a.href)),base+row.link.slice(1))
      }
      const codes=width===1280?rows:rows.filter(r=>[1,5,6,13,15,17,54,85,96,104,108,111,114,204].includes(r.lab))
      for(const row of codes)await match(row)
      await clear.press('Enter')
      must(await search.evaluate(e=>e===document.activeElement),'reset focus')
      await filter.selectOption('standalone')
      eq(await links.count(),117)
      await search.fill('Lab85')
      eq(await links.count(),0)
      await filter.selectOption('course')
      eq(await links.count(),1)
      await search.fill('')
      eq(await links.count(),87)
      await search.fill('Ｌａｂ　８５ 结构化')
      eq(await links.count(),1)
      await p.locator('.course-filter').evaluate(e=>e.scrollIntoView({behavior:'instant',block:'center'}))
      const file='single-'+width+'.png'
      await p.screenshot({path:out+'/'+file,animations:'disabled'})
      pictures.push({width,file,kind:'single'})
      await clear.click()
      const since=await p.evaluate(()=>performance.timeOrigin)
      for(const lab of [6,13,15,17,85,96,110,204]){
        const row=rows.find(r=>r.lab===lab)
        await match(row)
        if(lab%2===0)await links.press('Enter')
        else await links.click()
        await p.waitForFunction(href=>decodeURIComponent(location.href)===href,base+row.link.slice(1))
        let offset=null
        if(row.fragment){
          await p.waitForFunction(x=>{
            const el=document.getElementById(x)
            if(!el||!el.offsetHeight)return false
            const box=el.getBoundingClientRect()
            return box.top>=0&&box.top<innerHeight-10
          },row.fragment)
          offset=await p.evaluate(x=>Math.round(document.getElementById(x).getBoundingClientRect().top),row.fragment)
        }else await p.locator('.queue-lab').waitFor()
        opened.push({width,lab,offset})
        await p.goBack()
        await p.waitForURL(index)
        await search.waitFor()
        eq(await search.inputValue(),'Lab '+lab)
        eq(await links.count(),1)
      }
      eq(await p.evaluate(()=>performance.timeOrigin),since)
      await clear.click()
      eq(await links.count(),204)
      cases.push({width,numbers:codes.length,standalone:117,embedded:87})
    }finally{await ctx.close()}
  }
  return {errors,cases,pictures,opened}
}
