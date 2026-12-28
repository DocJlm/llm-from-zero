async page=>{
  const {base,folder,terms}=__CONFIG__
  const ctx=await page.context().browser().newContext({viewport:{width:320,height:1220},hasTouch:true,acceptDownloads:true,locale:'zh-CN',reducedMotion:'reduce'})
  const errors=[],shots=[],panels=[],visits=[],pool=[],files=[]
  const check=(ok,msg)=>{if(!ok)throw Error(JSON.stringify(msg))}
  try{
    const p=await ctx.newPage()
    p.setDefaultTimeout(15000)
    p.on('pageerror',e=>errors.push(e.message.slice(0,144)))
    p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text().slice(0,144))})
    p.on('response',r=>{if(r.status()>=400)errors.push(r.status())})
    p.on('request',r=>{if(/^https?:/.test(r.url())&&!r.url().startsWith(base))errors.push('external')})
    const center=async el=>el.evaluate(e=>e.scrollIntoView({block:'center',behavior:'instant'}))
    const main=p.locator('main')
    const checkPage=async (width,name)=>{
      await p.evaluate(async()=>{await document.fonts.ready
        await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))})
      const stats=await main.evaluate(el=>({
        errors:el.querySelectorAll('.katex-error').length,
        overflow:document.documentElement.scrollWidth-innerWidth,
        math:el.querySelectorAll('.katex').length
      }))
      check(stats.overflow<=1&&!stats.errors,[width,name,stats])
      return stats
    }
    for(const width of [320,1280]){
      await p.setViewportSize({width,height:1220})
      await p.goto(base+'zh-cn/labs/glmv-curriculum-sampling',{waitUntil:'networkidle'})
      await p.evaluate(w=>{
        document.documentElement.classList.toggle('dark',w===320)
        document.documentElement.style.setProperty('--ev-doc-font-size',(w===320?22:17)+'px')
      },width)
      const lab=await checkPage(width,'lab')
      const link=main.locator('a[href$="glmv-curriculum-sampling-v3.zip"]')
      check(await link.count()===1,width)
      await center(link)
      const download=p.waitForEvent('download')
      if(width===320)await link.tap()
      else await link.press('Enter')
      const d=await download
      const file='lab130-'+width+'.zip'
      check(d.suggestedFilename()==='glmv-curriculum-sampling-v3.zip',d.suggestedFilename())
      await d.saveAs(folder+'/'+file)
      files.push({width,file,lab})
      for(const [q,key] of terms){
        const expected=base+'zh-cn/papers/'+key
        await p.getByRole('button',{name:'搜索教程',exact:true}).click()
        const panel=p.locator('.VPLocalSearchBox')
        await panel.locator('input[type=search]').fill(q)
        const first=panel.locator('a.result').first()
        await first.waitFor()
        check(await first.evaluate(el=>el.href)===expected,[q,await first.getAttribute('href')])
        await first.click()
        await p.waitForURL(expected)
        const id=key.split('#')[1]
        await p.waitForFunction(id=>{const h=document.getElementById(id),y=h?.getBoundingClientRect().top
          return y>20&&y<innerHeight-10},id)
        const h=main.locator('#'+id)
        const stats=await checkPage(width,id)
        check(stats.math>0&&await h.isVisible(),[key,stats])
        visits.push({width,q,key,...stats})
        if(id==='two-pools'){
          const box=main.locator('.glmv-lab[data-glmv-mode=pool]')
          await center(box)
          const prob=box.locator('[data-value=probability]')
          const group=box.locator('input')
          const response=box.locator('[data-value=q]')
          const row={width}
          for(const [n,label] of [[10,'88.0498%'],[11,'96.1031%']]){
            await group.fill(String(n))
            const value=await prob.innerText()
            check(value===label,[n,value])
            row[n]=value
          }
          check(await response.innerText()==='87.5%','wrong yield')
          await box.locator('select').last().selectOption('1')
          check(await response.innerText()==='0%','no signal')
          await box.locator('select').last().selectOption('4')
          check(await response.innerText()==='87.5%','not restored')
          pool.push(row)
        }
        const table=h.locator('xpath=following-sibling::table[1]')
        await h.evaluate(e=>window.scrollBy({top:e.getBoundingClientRect().top-94,behavior:'instant'}))
        const shot=id+'-'+width+'.png'
        await p.screenshot({path:folder+'/'+shot,animations:'disabled'})
        shots.push(shot)
        const count=await table.count()
        if(count){
          const view=await table.evaluate(t=>{
            const start=t.scrollLeft
            t.scrollLeft=t.scrollWidth
            return [start,t.scrollWidth,t.clientWidth,t.scrollLeft]
          })
          check(view[1]-view[2]<=1||view[3]>view[0],[width,key,view])
        }
        const items=main.locator('.vp-doc details:not(section details) > summary')
        const n=await items.count()
        check(n===6,[width,key,n])
        for(let j=0;j<n;j++){
          const button=items.nth(j)
          await center(button)
          if(width===320)await button.tap()
          else await button.press('Enter')
          const size=await button.evaluate(e=>{
            const a=e.parentElement.cloneNode(true)
            a.querySelector('summary').remove()
            return a.open?a.textContent.trim().length:0
          })
          check(size>0&&await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth<=1),[width,key,j,size])
          await center(button)
          if(width===320)await button.tap()
          else await button.press('Enter')
          check(!await button.evaluate(e=>e.parentElement.open),'closing')
          panels.push([width,id,j,size])
        }
      }
    }
    return {errors,visits,panels,files,pool,shots}
  }finally{await ctx.close()}
}
