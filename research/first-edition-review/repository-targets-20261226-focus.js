async page=>{
  const {url,out,styles}=__CONFIG__
  const tested=[]
  for(const [width,size] of [[1280,17],[320,22],[390,17],[960,17]]){
    const ctx=await page.context().browser().newContext({viewport:{width,height:940},reducedMotion:'reduce'})
    try{
      const p=await ctx.newPage()
      await p.goto(url)
      const panel=p.locator('.training-rates')
      await panel.waitFor({timeout:45000})
      await p.waitForTimeout(400)
      if(size===22){
        const settings=p.getByRole('button',{name:'阅读设置',exact:true})
        await settings.click()
        await p.getByRole('slider',{name:/字号/}).press('End')
        await settings.click()
      }
      await p.waitForFunction(n=>getComputedStyle(document.querySelector('main .vp-doc p')).fontSize===n+'px',size)
      await p.evaluate(()=>document.fonts.ready.then(()=>true))
      for(const [index,style] of styles.entries()){
        const tag=style?await p.addStyleTag({content:style}):null
        const summary=panel.locator('summary')
        const input=panel.locator('input:checked')
        await summary.focus()
        await input.evaluate(input=>window.scrollBy({top:input.getBoundingClientRect().top-8,behavior:'instant'}))
        await p.waitForTimeout(250)
        await p.keyboard.press('Shift+Tab')
        await p.waitForTimeout(400)
        const hit=await panel.evaluate(panel=>{
          const input=panel.querySelector('input:checked'), box=input.getBoundingClientRect()
          const x=box.left+box.width/2,y=box.top+box.height/2
          const above=document.elementFromPoint(x,y)
          const nav=above?.closest('.VPNav,.VPLocalNav,.VPNavBar,.reading-progress')
          return {focused:input===document.activeElement,top:box.top,labelTop:input.closest('label').getBoundingClientRect().top,
            visible:above===input,owner:above?.nodeName,bar:nav?.className??null,
            bottom:nav?.getBoundingClientRect().bottom??null}
        })
        const file='near-'+width+'-'+index+'.png'
        await p.screenshot({path:out+'/'+file,clip:{x:0,y:0,width,height:220}})
        tested.push({width,size,index,file,hit})
        if(tag)await tag.evaluate(e=>e.remove())
      }
    } finally {await ctx.close()}
  }
  return {tested}
}
