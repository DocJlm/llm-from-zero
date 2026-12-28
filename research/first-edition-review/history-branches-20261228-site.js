async page=>{
  const {base,folder}=__CONFIG__
  const errors=[],visits=[],images=[]
  const assert=(cond,v)=>{if(!cond)throw Error(JSON.stringify(v))}
  const c=await page.context().browser().newContext({viewport:{width:320,height:1140},hasTouch:true,reducedMotion:'reduce'})
  try{
    const p=await c.newPage()
    p.setDefaultTimeout(20000)
    p.on('pageerror',e=>errors.push(e.message.slice(0,120)))
    p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text().slice(0,120))})
    p.on('response',r=>{if(r.status()>=400)errors.push(r.status())})
    const response=await p.goto(base+'zh-cn/labs/hybrid-history',{waitUntil:'networkidle'})
    assert(response.ok(),'page')
    const area=p.locator('main .history-lab')
    await area.waitFor()
    await p.evaluate(()=>document.fonts.ready)
    for(const width of [320,1280]){
      await p.setViewportSize({width,height:1140})
      await p.evaluate(n=>document.documentElement.style.setProperty('--ev-doc-font-size',n+'px'),width===320?22:17)
      const select=area.locator('select')
      const values=await select.evaluateAll(nodes=>nodes.map(n=>Array.from(n.options,o=>Number(o.value))))
      assert(values.map(a=>a.length).join(',')==='11,3,2',values)
      for(const bytes of values[2]){
        await select.nth(2).selectOption(String(bytes))
        for(const batch of values[1]){
          await select.nth(1).selectOption(String(batch))
          for(const tokens of values[0]){
            await select.nth(0).selectOption(String(tokens))
            const data=await area.evaluate(n=>{
              const cells=Array.from(n.querySelectorAll('dd'))
              return {names:Array.from(n.querySelectorAll('.history-row strong'),e=>e.textContent),
                amounts:cells.map(e=>Number(e.textContent.replace(/\D/g,''))),
                delta:n.querySelector('.history-gap').textContent.replace(/\s+/g,''),
                extra:Math.max(document.documentElement.scrollWidth-innerWidth,n.scrollWidth-n.clientWidth,
                  ...cells.map(e=>e.scrollWidth-e.clientWidth))}
            })
            assert(data.extra<=1,{width,bytes,batch,tokens,data})
            assert(data.names.join(',')==='Micro,H-Micro,H-Tiny,H-Small',data.names)
            visits.push({width,bytes,batch,tokens,amounts:data.amounts,delta:data.delta})
            if(batch===2&&bytes===2&&tokens===529){
              const file='history-'+width+'.png'
              // Keep the sticky header out of this tall component-only capture.
              // Restore the measured viewport before testing the next option.
              await p.setViewportSize({width,height:width===320?2850:1650})
              await area.evaluate(n=>n.scrollIntoView({block:'center',behavior:'instant'}))
              await area.screenshot({path:folder+'/'+file,animations:'disabled'})
              await p.setViewportSize({width,height:1140})
              images.push(file)
            }
          }
        }
      }
    }
  }finally{await c.close()}
  return {visits,images,errors}
}
