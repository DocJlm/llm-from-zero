async page=>{
  const {base,folder}=__CONFIG__
  const ctx=await page.context().browser().newContext({viewport:{width:320,height:1600},hasTouch:true,locale:'zh-CN',reducedMotion:'reduce'})
  const pictures=[],cases=[],sizes=[],errors=[]
  const ensure=(x,info)=>{if(!x)throw Error(JSON.stringify(info))}
  try{
    const p=await ctx.newPage()
    p.on('pageerror',e=>errors.push(e.message.slice(0,120)))
    p.on('response',r=>{if(r.status()>=400)errors.push(r.status())})
    p.on('request',r=>{if(/^https?:/.test(r.url())&&!r.url().startsWith(base))errors.push('external')})
    p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text().slice(0,125))})
    await p.goto(base+'#last-played-frame',{waitUntil:'networkidle'})
    const box=p.locator('main .stop-playback')
    await box.waitFor()
    const ranges=box.getByRole('slider')
    const checks=box.getByRole('checkbox')
    const reset=box.getByRole('button',{name:'恢复示例'})
    const center=async el=>el.evaluate(e=>e.scrollIntoView({block:'center',behavior:'instant'}))
    const activate=async (el,width)=>{
      await center(el)
      if(width===320)await el.tap()
      else {
        await el.focus()
        await el.press('Space')
        ensure(await el.evaluate(e=>document.activeElement===e),'focus')
      }
    }
    const inspect=async (width,font,expected)=>{
      const state=await box.evaluate(el=>({
        status:el.querySelector('[role=status] strong').textContent,
        values:[...el.querySelectorAll('input')].map(x=>x.type==='range'?Number(x.value):x.checked),
        spans:[...el.querySelectorAll('li b')].map(n=>n.textContent.split('–').map(Number)),
        track:[...el.querySelectorAll('.track span')].map(n=>[n.className,n.getBoundingClientRect().width/(n.parentElement.getBoundingClientRect().width-
            parseFloat(getComputedStyle(n.parentElement).borderLeftWidth)-parseFloat(getComputedStyle(n.parentElement).borderRightWidth))*1000])
      }))
      const [d,q,flush,reject]=state.values
      const t=d+40+(flush?0:q)
      const last=reject?t:Math.max(d+100,t)+60
      ensure((expected===undefined||last===expected)&&state.status.includes(' '+last+' 毫秒')&&state.spans.at(-1)[1]===last,state)
      ensure(state.track.length===state.spans.length&&state.track.every(([,v],i)=>Math.abs(v-state.spans[i][1]+state.spans[i][0])<.2),state)
      ensure(state.track.some(([k])=>k==='gap')===(!reject&&t<d+100),state)
      cases.push({width,font,...state})
    }
    for(const width of [320,390,768,1280])for(const font of [17,22]){
      await p.setViewportSize({width,height:1600})
      await p.evaluate(async f=>{
        document.documentElement.style.setProperty('--ev-doc-font-size',f+'px')
        document.documentElement.classList.toggle('dark',f===22)
        await document.fonts.ready
        await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))
      },font)
      await activate(reset,width)
      await inspect(width,font,600)
      await activate(checks.first(),width)
      await inspect(width,font,340)
      await center(box)
      const geometry=await box.evaluate(el=>{
        const r=el.getBoundingClientRect()
        return {font:parseFloat(getComputedStyle(el).fontSize),left:r.left,right:r.right,
          outside:document.documentElement.scrollWidth-innerWidth,
          inside:[el,...el.querySelectorAll('li,button,div,label,strong,b,p')].filter(x=>x.clientWidth&&x.scrollWidth>x.clientWidth+1).map(x=>[x.className,x.clientWidth,x.scrollWidth]),
          heights:[...el.querySelectorAll('input[type=range],button,.policies label')].map(q=>q.getBoundingClientRect().height),
          hits:[...el.querySelectorAll('input,button')].map(e=>{const b=e.getBoundingClientRect();return e===document.elementFromPoint(b.left+b.width/2,b.top+b.height/2)})}
      })
      ensure(geometry.left>=0&&geometry.right<=width+1&&geometry.outside<=1&&!geometry.inside.length&&Math.abs(geometry.font-font)<.1&&geometry.heights.every(h=>h>=44)&&geometry.hits.every(Boolean),[width,font,geometry])
      sizes.push({width,...geometry})
      if(width===320&&font===22||width===1280&&font===17){
        const file='timeline-'+width+'.png'
        await box.screenshot({path:folder+'/'+file,animations:'disabled'})
        pictures.push(file)
      }
      await activate(checks.last(),width)
      await inspect(width,font,220)
      await activate(checks.first(),width)
      await inspect(width,font,540)
      await activate(reset,width)
      await ranges.first().press('End')
      await ranges.last().press('End')
      await inspect(width,font,980)
      await ranges.first().press('Home')
      await ranges.last().press('Home')
      await inspect(width,font,220)
    }
    return {errors,sizes,cases,pictures}
  }finally{await ctx.close()}
}
