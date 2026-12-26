async page=>{
  const {base,out,side}=__CONFIG__
  const screens=[]
  for(const width of [320,390,1440]){
    const ctx=await page.context().browser().newContext({viewport:{width,height:1080},colorScheme:width===320?'dark':'light',reducedMotion:'reduce'})
    try{
      const p=await ctx.newPage()
      await p.goto(base+'zh-cn/labs/tool-queues')
      const panel=p.locator('.queue-lab'),chart=panel.locator('.q-chart')
      await panel.waitFor()
      await panel.getByRole('button',{name:'BDCE',exact:true}).click()
      for(const size of [17,22]){
        if(size===22){
          const settings=p.getByRole('button',{name:'阅读设置',exact:true})
          await settings.click()
          await p.getByRole('slider',{name:/字号/}).press('End')
          await settings.click()
        }
        await p.waitForFunction(n=>getComputedStyle(document.querySelector('.vp-doc p')).fontSize===n+'px',size)
        await p.evaluate(()=>document.fonts.ready.then(()=>true))
        await chart.evaluate(e=>e.scrollIntoView({block:'center',behavior:'instant'}))
        const data=await chart.evaluate(box=>{
          const keys=[...box.querySelectorAll('.axis .rail span')]
          const names=keys.map(el=>el.innerText)
          const lines=keys.map(el=>{
            const range=document.createRange()
            range.selectNodeContents(el)
            return new Set(Array.from(range.getClientRects(),r=>Math.round(r.top))).size
          })
          const rect=el=>el.getBoundingClientRect()
          const bounds=keys.map(rect)
          const conflict=bounds.some((r,i)=>i>0 && r.left<bounds[i-1].right)
          const top=rect(box.querySelector('.job')).top
          const crossing=bounds.filter(b=>b.bottom>top+1).length
          const last=rect(box.querySelector('.axis > span:last-child'))
          const first=rect(box.querySelector('.axis > span:first-child'))
          return {names,lines,conflict,crossing,clip:bounds[0].left<first.left||bounds.at(-1).right>=last.right,
                  page:document.documentElement.scrollWidth-innerWidth}
        })
        const file=side+'-'+width+'-'+size+'.png'
        await chart.screenshot({path:out+'/'+file,animations:'disabled'})
        screens.push({width,size,data,file})
      }
    }finally{await ctx.close()}
  }
  return {screens}
}
