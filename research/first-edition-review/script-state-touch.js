async page=>{
  const {root,shot}=__CONFIG__
  const context=await page.context().browser().newContext({
    isMobile:true,hasTouch:true,viewport:{width:360,height:800},locale:'zh-CN',
    deviceScaleFactor:2,colorScheme:'dark',reducedMotion:'reduce'
  })
  try {
    const p=await context.newPage()
    const errors=[]
    p.on('pageerror',e=>errors.push(e.message))
    p.on('console',m=>{if(m.type()==='error')errors.push(m.text())})
    await p.goto(root+'labs/script-state#choose-word')
    const section=p.locator('main .script-state')
    await section.waitFor()
    await p.waitForTimeout(720)
    const check=async()=>section.evaluate(el=>({
      winner:el.querySelector('.won').textContent.trim(),reply:el.querySelector('.reply').textContent,
      slot:el.querySelector('.slot').textContent,dark:document.documentElement.classList.contains('dark'),
      coarse:matchMedia('(pointer:coarse)').matches,overflow:el.scrollWidth-el.clientWidth,
      page:document.documentElement.scrollWidth-innerWidth
    }))
    const trace=[await check()]
    await section.locator('label').nth(1).tap()
    trace.push(await check())
    await section.getByRole('button',{name:'再发同一句'}).tap()
    trace.push(await check())
    await section.evaluate(el=>el.scrollIntoView({behavior:'instant',block:'center'}))
    await p.screenshot({path:shot})
    await section.getByRole('button',{name:'回到第一句'}).tap()
    trace.push(await check())
    return {trace,errors}
  } finally { await context.close() }
}
