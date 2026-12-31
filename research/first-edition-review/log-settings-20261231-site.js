async page => {
  const {base,first,second,folder}=__CONFIG__
  const cases=[],errors=[]
  const ok=(v,msg)=>{if(!v)throw Error(JSON.stringify(msg).slice(0,300))}
  for (const width of [320,390,768,1280]) for(const font of [17,22]){
    const mobile=width<768
    const ctx=await page.context().browser().newContext({
      viewport:{width,height:1000},hasTouch:mobile,colorScheme:font===22?'dark':'light',
      reducedMotion:'reduce',locale:'zh-CN'})
    try{
      const p=await ctx.newPage()
      p.setDefaultTimeout(12000)
      p.on('pageerror',e=>errors.push(e.message.slice(0,120)))
      p.on('response',res=>{if(res.status()>=400)errors.push([res.status(),res.url().split('/').at(-1)])})
      p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text().slice(0,132))})
      p.on('request',r=>{if(/^https?:/.test(r.url())&&(!r.url().startsWith(base)||r.method()!=='GET'))errors.push('external')})
      const press=async (control,key='Enter')=>{
        await control.evaluate(el=>el.scrollIntoView({behavior:'instant',block:'center'}))
        if(mobile)await control.tap()
        else await control.press(key)
      }
      const zoom=()=>p.evaluate(async n=>{
        document.documentElement.style.setProperty('--ev-doc-font-size',n+'px')
        await document.fonts.ready
      },font)
      const follow=async to=>{
        await press(p.locator('main a[href$="#'+to.split('#')[1]+'"]:not(.header-anchor)').first())
        await p.waitForURL(base+to)
        await p.locator('main #'+to.split('#')[1]).waitFor()
        await zoom()
      }
      ok((await p.goto(base+first,{waitUntil:'networkidle'})).ok(),width)
      await zoom()
      const image=width+'-'+font+'.png'
      let worst=0
      const reveal=async (label,phrase,shot)=>{
        const s=p.locator('main summary').filter({hasText:label})
        await press(s)
        const d=s.locator('..')
        ok(await d.evaluate(el=>el.open)&& (await d.innerText()).includes(phrase),label)
        const layout=await d.evaluate(el=>[el.clientWidth,el.clientHeight,parseFloat(getComputedStyle(el.querySelector('p')).fontSize),
          document.documentElement.scrollWidth-innerWidth,el.scrollWidth-el.clientWidth])
        worst=Math.max(worst,layout[3],layout[4])
        const visible=async el=>el.evaluate(node=>{
          node.scrollIntoView({behavior:'instant',block:'center'})
          const r=node.getBoundingClientRect()
          return r.top>=0&&r.bottom<=innerHeight&&node.contains(document.elementFromPoint(r.left+r.width/2,r.top+r.height/2))
        })
        ok(await visible(s),['summary',width,font])
        ok(await visible(d.locator('p').last()),['last paragraph',width,font])
        if(shot){
          const taller=layout[1]+248>1000
          if(taller)await p.setViewportSize({width,height:layout[1]+248})
          ok(await visible(d),['full capture',width,font])
          await d.screenshot({path:folder+'/'+image,animations:'disabled'})
          if(taller)await p.setViewportSize({width,height:1000})
        }
        return layout
      }
      const shot=(width===320||width===1280)===(font===22)
      const firstLayout=await reveal('用消息的开头','先设置 WARNING 筛选命中 0 条',shot)
      await follow(second)
      const secondLayout=await reveal('为什么新输出','logging.getLogger().handlers',!shot)
      const lab=p.locator('main .cell-lab')
      const traces=[]
      for(const order of ['ABBC','ACBC','ABC']){
        await press(lab.getByRole('button',{name:order,exact:true}))
        const trace=await lab.locator('.cell-trace strong').innerText()
        ok(trace===order.split('').join(' → '),[trace,order])
        traces.push(await lab.getByRole('status').innerText())
      }
      ok(new Set(traces).size===3,traces)
      await follow(first)
      cases.push({width,font,layout:[firstLayout,secondLayout],worst,traces,count:traces.length,
                  image,lesson:shot?206:210,back:p.url()===base+first})
    }finally{await ctx.close()}
  }
  return {cases,errors}
}
