async page=>{
 const {url,folder}=__CONFIG__
 const pictures=[]
 const results=[]
 const errors=[]
 for(const [width,height,size] of [[320,670,22],[320,670,17],[340,720,22],[360,740,22],[390,800,17],[390,800,22],[768,940,22]]){
   const ctx=await page.context().browser().newContext({viewport:{width,height},isMobile:true,hasTouch:true,reducedMotion:'reduce'})
   try {
    const p=await ctx.newPage()
    p.on('pageerror',e=>errors.push(e.message.slice(0,160)))
    await p.goto(url)
    const settings=p.getByRole('button',{name:'阅读设置',exact:true})
    await settings.waitFor()
    if(size===22){
      await settings.tap()
      await p.getByRole('slider',{name:/字号/}).press('End')
      await settings.tap()
    }
    await p.locator('main .vp-doc p').first().waitFor()
    await p.waitForFunction(n=>getComputedStyle(document.querySelector('main .vp-doc p')).fontSize===n+'px',size)
    await p.evaluate(()=>document.fonts.ready.then(()=>true))
    await p.waitForTimeout(950)
    const panel=p.getByRole('region',{name:'倒序读取练习记录'})
    for(const sample of [0,1]) {
    await panel.getByRole('group',{name:'选择记录'}).getByRole('button').nth(sample).tap()
    const next=panel.getByRole('button',{name:'下一步'})
    await next.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
    await p.waitForTimeout(320)
    const initial=await next.boundingBox()
    const point={x:Math.round(initial.x+initial.width/2),y:Math.round(initial.y+initial.height/2)}
    const readings=[]
    for(let n=0;n<5;n++){
      if(n>0){
        await p.touchscreen.tap(point.x,point.y)
        await p.waitForTimeout(240)
      }
      const b=await next.boundingBox()
      if(width===320 && size===22 && sample===1 && (n===1 || n===2)) {
        const file='touch-'+n+'.png'
        await p.screenshot({path:folder+'/'+file})
        pictures.push({file})
      }
      const record=await panel.locator('.numbers b').allTextContents()
      readings.push({top:b.y,h:b.height,record,inside:b.y<=point.y&&point.y<b.y+b.height})
    }
    const overflow=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
    results.push({width,height,size,sample,point,readings,overflow})
    }
   }finally{await ctx.close()}
 }
 return {results,errors,pictures}
}
