async page=>{
  const {base,css,folder}=__CONFIG__
  const context=await page.context().browser().newContext({viewport:{width:320,height:740},hasTouch:true,reducedMotion:'reduce',locale:'zh-CN'})
  const errors=[],hits=[],checks=[],images=[]
  const need=(v,tag)=>{if(!v)throw Error(JSON.stringify(tag))}
  try{
    const p=await context.newPage()
    p.on('pageerror',e=>errors.push(e.message.slice(0,120)))
    p.on('response',r=>{if(r.status()>=400)errors.push(r.status())})
    p.setDefaultTimeout(13500)
    const shot=async name=>{
      const file=name+'.png'
      await p.screenshot({path:folder+'/'+file,animations:'disabled'})
      images.push(file)
    }
    const center=async (loc,tag)=>{
      await loc.evaluate(n=>n.scrollIntoView({behavior:'instant',block:'center'}))
      await p.waitForTimeout(250)
      const gap=await loc.evaluate(n=>{
        const r=n.getBoundingClientRect(),x=r.left+r.width/2,y=r.top+r.height/2
        return {ok:n.contains(document.elementFromPoint(x,y)),y,height:r.height}
      })
      need(gap.ok&&gap.y>0&&gap.y<740,[tag,gap])
      hits.push([tag,gap.height])
    }
    await p.goto(base+'zh-cn/labs/label-channel-pruning',{waitUntil:'networkidle'})
    const controls=p.locator('main .prune-lab select')
    for(let i=0;i<3;i++){
      const control=controls.nth(i)
      await center(control,'choice '+i)
      await control.focus()
      await control.press('End')
      await control.press('Enter')
      need(await control.evaluate(n=>n.selectedIndex===n.length-1),'selection '+i)
    }
    await shot('narrow-control')
    const box=p.locator('main .prune-lab input')
    await center(box,'step')
    await box.tap()
    need(await box.isChecked(),'update')
    await p.goto(base+'zh-cn/papers/phi-textbooks',{waitUntil:'networkidle'})
    const root=p.locator('main .pairing')
    const measured=()=>root.locator('select,button,input').evaluateAll(a=>a.map(v=>v.getBoundingClientRect().height))
    const before=await measured()
    // Restrict the temporary presentation change to this instance of the running example.
    const scope=await root.evaluate(el=>el.getAttributeNames().find(n=>n.startsWith('data-v-')))
    need(scope,'scope')
    await p.addStyleTag({content:css.replaceAll('data-v-sample',scope)})
    for(const width of [320,390,768,1280]){
      await p.setViewportSize({width,height:740})
      for(const font of [17,22]){
        await p.evaluate(([n,d])=>{
          document.documentElement.style.setProperty('--ev-doc-font-size',n+'px')
          document.documentElement.classList.toggle('dark',d)
        },[font,width===390||width===768])
        await p.evaluate(async()=>{await document.fonts.ready;await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))})
        const sizes=await measured()
        const state=await root.evaluate(el=>({
          overflow:document.documentElement.scrollWidth-innerWidth,
          boxes:[...el.querySelectorAll('div,select,button,label')].filter(n=>n.clientWidth>0&&n.scrollWidth>n.clientWidth+1).length,
          lines:el.querySelector('.answer strong').getClientRects().length,font:parseFloat(getComputedStyle(el).fontSize)
        }))
        need(sizes.length===5&&sizes.every(v=>v>=44)&&state.overflow<=1&&!state.boxes&&state.lines===1&&state.font===font,[sizes,state])
        checks.push({width,font,sizes,state})
        if(font===17){
          const max=root.getByRole('button',{name:'最多翻转'})
          await center(max,'max '+width)
          await max.tap()
          need(await root.locator('.answer strong').textContent()==='86 题','86')
          const handle=root.getByRole('slider').last()
          await center(handle,'slider '+width)
          await handle.press('ArrowRight')
          need(await root.locator('.answer strong').textContent()==='84 题','84')
          if(width===390||width===1280)await shot('fit-'+width)
          await root.getByRole('button',{name:'最少翻转'}).click()
        }
      }
    }
    return {before,hits,checks,errors,images}
  }finally{await context.close()}
}
