async page=>{
  const {site,work,mode}=__CONFIG__
  const errors=[], checks=[]
  const watch=p=>{
    p.on('pageerror',error=>errors.push(error.message))
    p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text())) errors.push(m.text())})
  }
  const run=async(p,touch)=>{
    watch(p)
    const key=touch?'touch':'keyboard'
    const events=[]
    const box=p.locator('.parallel-cards')
    const stop=async (el,name,snap=false)=>{
      await p.waitForTimeout(280)
      const info=await el.evaluate(n=>{
        const r=n.getBoundingClientRect(),x=r.left+r.width/2
        const tests=[r.top+3,r.top+r.height/2,r.bottom-3]
        return {focused:n===document.activeElement, top:r.top, bottom:r.bottom,
          hits:tests.map(y=>n.contains(document.elementFromPoint(x,y))),
          scroll:scrollY,overflow:document.documentElement.scrollWidth-innerWidth}
      })
      const shot=snap?mode+'-short-'+key+'-'+name+'.png':null
      if (snap) await p.screenshot({path:work+'/'+shot})
      events.push({name,...info,shot})
    }
    await p.goto(site+'course/08-data-pretraining/data-cleaning-dedup#parallel-cards')
    await box.waitFor()
    await p.evaluate(()=>document.fonts.ready.then(()=>true))
    await p.waitForTimeout(930)
    const buttons=box.getByRole('button'),list=box.locator('select')
    if(touch) {
      await buttons.nth(1).tap()
      await list.selectOption('2')
      await stop(list,'list',true)
    } else {
      await p.locator('#parallel-cards').focus()
      for(let i=0;i<8;i++){
        await p.keyboard.press('Tab')
        if(await buttons.first().evaluate(n=>n===document.activeElement))break
      }
      await stop(buttons.first(),'position')
      await p.keyboard.press('Tab')
      await stop(buttons.nth(1),'word')
      await p.keyboard.press('Enter')
      await p.keyboard.press('Tab')
      await stop(buttons.nth(2),'id')
      await p.keyboard.press('Tab')
      await list.waitFor({timeout:3000})
      await p.keyboard.press('Home')
      await p.keyboard.press('ArrowDown')
      await p.keyboard.press('ArrowDown')
      await stop(list,'list',true)
    }
    const index=await list.inputValue()
    for(const i of [0,4]){
      const node=box.locator('.pair').nth(i)
      await node.evaluate(n=>n.scrollIntoView({block:'center',behavior:'instant'}))
      await stop(node,'pair'+(i+1),true)
    }
    checks.push({key,index,events})
  }
  await page.emulateMedia({reducedMotion:'reduce'})
  await page.setViewportSize({width:320,height:568})
  await run(page,false)
  const ctx=await page.context().browser().newContext({viewport:{width:360,height:740},
    isMobile:true,hasTouch:true,locale:'zh-CN',colorScheme:'dark',reducedMotion:'reduce'})
  try { await run(await ctx.newPage(),true) } finally {await ctx.close()}
  return {errors,checks}
}
