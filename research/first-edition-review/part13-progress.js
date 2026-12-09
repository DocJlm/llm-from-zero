async page=>{
  const {root,out}=__CONFIG__
  const errors=[],checks=[]
  const need=(ok,why)=>{if(!ok)throw Error(why)}
  const observe=p=>{
    p.on('pageerror',e=>errors.push(e.message))
    p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  }
  const url=root+'/course/02-computer-python/python-install-environments'
  const start=async(p,at)=>{
    await p.locator('main h1').waitFor()
    await p.evaluate(()=>document.fonts.ready.then(()=>true))
    await p.waitForTimeout(350)
    await p.evaluate(percent=>scrollTo({top:(document.documentElement.scrollHeight-innerHeight)*percent/100,behavior:'instant'}),at)
    await p.locator('.reading-progress').waitFor()
    await p.waitForFunction(at=>document.querySelector('.reading-progress')?.getAttribute('aria-label').includes('进度 '+at+'%'),at)
    await p.waitForTimeout(280)
  }
  const checkTop=async p=>{
    await p.waitForFunction(()=>scrollY===0,null,{timeout:7000})
    await p.locator('.reading-progress').waitFor({state:'hidden'})
    await p.waitForTimeout(300)
  }
  const position=p=>p.evaluate(()=>Math.round(scrollY*100/(document.documentElement.scrollHeight-innerHeight)))
  observe(page)
  for(const width of [320,768,1280]){
    const mobile=width<960
    await page.setViewportSize({width,height:900})
    await page.emulateMedia({colorScheme:width===320?'dark':'light',reducedMotion:'reduce'})
    await page.goto(url)
    const button=page.locator('.reading-progress')
    await start(page,40)
    const drag=async (forward)=>{
      const r=await button.boundingBox()
      const x=r.x+r.width/2,y=r.y+r.height/2
      const dx=mobile?(forward?45:-45):0
      const dy=mobile?0:(forward?-60:60)
      await page.mouse.move(x,y)
      await page.mouse.down()
      await page.mouse.move(x+dx,y+dy,{steps:6})
      await page.mouse.up()
      await page.waitForTimeout(340)
      const value=await position(page)
      const label=await button.getAttribute('aria-label')
      need(label.includes('进度 '+value+'%'),'label '+label)
      return value
    }
    const forward=await drag(true)
    need(forward>45,'forward '+forward)
    const back=await drag(false)
    need(Math.abs(back-40)<=1,'reverse '+back)
    const before=await page.evaluate(()=>scrollY)
    await page.goto(root+'/reading')
    await page.locator('main h1').waitFor()
    await page.goto(url)
    await page.waitForFunction(y=>Math.abs(scrollY-y)<=1,before,{timeout:6000})
    await page.waitForTimeout(420)
    const restored=await page.evaluate(()=>scrollY)
    need(Math.abs(restored-before)<=1,'restore '+[restored,before])
    if(mobile){
      const nav=page.locator('.VPLocalNav')
      await nav.locator('.VPLocalNavOutlineDropdown > button').click()
      await nav.locator('.items').waitFor()
      await page.keyboard.press('Escape')
      await nav.locator('.items').waitFor({state:'hidden'})
      const menu=nav.locator('.menu')
      await menu.click()
      await page.waitForFunction(()=>document.querySelector('.VPLocalNav .menu')?.getAttribute('aria-expanded')==='true')
      await page.keyboard.press('Escape')
      await page.waitForFunction(()=>document.querySelector('.VPLocalNav .menu')?.getAttribute('aria-expanded')==='false')
    }
    await page.waitForTimeout(320)
    const closed=await page.evaluate(()=>scrollY)
    need(Math.abs(restored-closed)<=1,'menu changed scroll position '+[restored,closed])
    if(mobile)need(await page.evaluate(()=>document.activeElement.matches('.VPLocalNav .menu')),'focus')
    await button.press('Enter')
    await checkTop(page)
    await start(page,55)
    await button.press('Space')
    await checkTop(page)
    await start(page,25)
    await button.click()
    await checkTop(page)
    checks.push({width,mobile,forward,back,before,restored,closed,top:['Enter','Space','click']})
  }
  const context=await page.context().browser().newContext({viewport:{width:360,height:840},hasTouch:true,reducedMotion:'reduce'})
  try{
    const phone=await context.newPage()
    observe(phone)
    await phone.goto(url)
    await start(phone,33)
    const marker=phone.locator('.VPLocalNav .reading-progress')
    await marker.tap()
    await checkTop(phone)
    checks.push({width:360,touch:'tap'})
  }finally{
    await context.close()
  }
  return {checks,errors}
}
