async page=>{
  const {base,folder,terms}=__CONFIG__
  const errors=[],checks=[]
  const ensure=(v,msg)=>{if(!v)throw Error(JSON.stringify(msg))}
  const ctx=await page.context().browser().newContext({viewport:{width:320,height:1220},hasTouch:true,locale:'zh-CN',reducedMotion:'reduce'})
  try{
    const p=await ctx.newPage()
    p.on('pageerror',e=>errors.push(e.message.slice(0,160)))
    p.on('response',r=>{if(r.status()>=400)errors.push(r.status())})
    p.on('request',r=>{if(/^https?:/.test(r.url())&&!r.url().startsWith(base))errors.push('external')})
    for(const [,key] of terms){
      await p.goto(base+'zh-cn/papers/'+key,{waitUntil:'networkidle'})
      const id=key.split('#')[1]
      const head=p.locator('main #'+id)
      const measure=()=>head.evaluate(h=>{
        const range=document.createRange(),lines={}
        const walk=document.createTreeWalker(h,NodeFilter.SHOW_TEXT)
        while(walk.nextNode()){
          const t=walk.currentNode
          if(t.parentElement.closest('a'))continue
          for(let j=0;j<t.length;j++){
            range.setStart(t,j);range.setEnd(t,j+1)
            const y=Math.round(range.getBoundingClientRect().top)
            lines[y]=(lines[y]||'')+t.data[j]
          }
        }
        const t=h.parentElement.querySelector('#'+h.id+' ~ table')
        const a=t.querySelector('tbody td')
        const formula=h.parentElement.querySelector('#'+h.id+' ~ .katex-block .katex-display')
        t.scrollLeft=0
        const left=a.getBoundingClientRect().left
        t.scrollLeft=t.scrollWidth
        const dx=Math.abs(a.getBoundingClientRect().left-left)
        const last=t.querySelector('tbody tr td:last-child').getBoundingClientRect()
        const box=t.getBoundingClientRect(),first=a.getBoundingClientRect()
        const covered=Math.max(0,last.right-box.right,first.right-last.left)
        const result={covered,lines:Object.values(lines).map(s=>s.trim()).filter(Boolean),table:[t.clientWidth,t.scrollWidth],dx,
          cellOverflow:[...t.querySelectorAll('th,td')].filter(e=>e.scrollWidth>e.clientWidth+1).map(e=>e.textContent.slice(0,18)),
          spill:document.documentElement.scrollWidth-innerWidth,last:t.scrollLeft,
          font:parseFloat(getComputedStyle(t).fontSize),math:formula?[formula.clientWidth,formula.scrollWidth]:null}
        t.scrollLeft=0
        return result
      })
      const ready=()=>p.evaluate(async()=>{await document.fonts.ready;await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))})
      for(const width of [320,390,768,1280])for(const font of [17,22]){
        await p.setViewportSize({width,height:1220})
        await p.evaluate(f=>{document.documentElement.style.setProperty('--ev-doc-font-size',f+'px')
          document.documentElement.classList.toggle('dark',f===22)},font)
        await ready()
        const after=await measure()
        ensure(!after.cellOverflow.length&&after.spill<=1&&after.dx<=1&&after.covered<=1, {width,font,id,after})
        if(id!=='coverage-count')ensure(after.last===0, {width,font,id,after})
        if(after.math)ensure(after.math[0]+1>=after.math[1],{width,font,id,after})
        const row={width,id,font,after}
        if(width===320&&font===22||width===1280&&font===17){
          const t=p.locator('main #'+id+' ~ table').first()
          await t.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
          row.file='table-'+id+'-'+width+'.png'
          if(id==='coverage-count')await t.evaluate(el=>el.scrollLeft=el.scrollWidth)
          await t.screenshot({path:folder+'/'+row.file,animations:'disabled'})
          if(after.math){
            const formula=p.locator('main #'+id+' ~ .katex-block').first()
            await formula.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
            row.equation='equation-'+id+'-'+width+'.png'
            await formula.screenshot({path:folder+'/'+row.equation,animations:'disabled'})
          }
        }
        checks.push(row)
      }
    }
    return {checks,errors}
  }finally{await ctx.close()}
}
