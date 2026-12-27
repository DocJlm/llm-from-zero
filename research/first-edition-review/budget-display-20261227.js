async page=>{
  const {base,folder,updated}=__CONFIG__
  const errors=[],results=[],pictures=[]
  const check=(ok,context)=>{if(!ok)throw Error(JSON.stringify(context))}
  const context=await page.context().browser().newContext({viewport:{width:320,height:935},reducedMotion:'reduce',hasTouch:true})
  try {
    const p=await context.newPage()
    p.setDefaultTimeout(30000)
    p.on('pageerror',e=>errors.push(e.message.slice(0,130)))
    p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text().slice(0,129))})
    p.on('response',r=>{if(r.status()>=400)errors.push(r.status())})
    p.on('request',r=>{if(/^https?:/.test(r.url())&&!r.url().startsWith(base))errors.push('external')})
    const home=base+'zh-cn/course/09-modern-architectures/architecture-budgets#count-output-head'
    await p.goto(home,{waitUntil:'networkidle'})
    await p.locator('main #count-output-head').waitFor()
    const table=p.locator('main table').filter({hasText:'第一档的参数属于哪里'})
    check(await table.count()===1,'table missing')
    await p.evaluate(()=>document.fonts.ready)
    const values=['19,298,688','49,152','42,531,840','384','19,298,688','81,178,752']
    const measure=async()=>table.evaluate(t=>{
      const wrap=t.closest('.model-comparison.compact-numbers')
      const r=t.getBoundingClientRect()
      const split=[],clipped=[]
      const amounts=[...t.querySelectorAll('tbody td:last-child')]
      for (const td of t.querySelectorAll('th,td')){
        const box=td.getBoundingClientRect()
        if(box.left<r.left-1||box.right>r.right+1||td.scrollWidth-td.clientWidth>1)clipped.push(td.textContent)
      }
      const digits=amounts.map((el,i)=>{
        const leaf=el.querySelector('strong')||el
        const range=document.createRange()
        range.selectNodeContents(leaf)
        const lines=[...range.getClientRects()].filter(rect=>rect.width>0&&rect.height>0)
        if(lines.length!==1)split.push(i)
        return leaf.textContent
      })
      return {wrapped:!!wrap,split,clipped,digits,tableOverflow:t.scrollWidth-t.clientWidth,
         pageOverflow:document.documentElement.scrollWidth-innerWidth,font:getComputedStyle(amounts[0]).fontSize,
         outside:r.left<0||r.right>innerWidth+1}
    })
    for(const width of [320,360,390,540,541,768,1024,1280]){
      await p.setViewportSize({width,height:935})
      for(const font of [17,22]){
        await p.evaluate(n=>document.documentElement.style.setProperty('--ev-doc-font-size',n+'px'),font)
        await p.evaluate(()=>document.fonts.ready)
        await table.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
        const observed=await measure()
        check(observed.wrapped===updated && JSON.stringify(observed.digits)===JSON.stringify(values),{width,font,observed})
        if(width===320){
          const file='budget-'+(updated?'updated':'before')+'-'+width+'-'+font+'.png'
          await p.screenshot({path:folder+'/'+file,animations:'disabled'})
          pictures.push({file,width,font})
        }
        if(!updated) await table.evaluate(t=>{
          const b=document.createElement('div')
          b.className='model-comparison compact-numbers'
          t.before(b)
          b.append(t)
        })
        const preview=await measure()
        check(preview.wrapped&&JSON.stringify(preview.digits)===JSON.stringify(values),{width,font,preview})
        results.push({width,font,observed,preview})
        if(!updated)await table.evaluate(t=>t.parentElement.replaceWith(t))
      }
    }
  }finally{await context.close()}
  return {errors,results,pictures}
}
