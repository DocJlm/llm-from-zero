async page => {
  const {width, theme, shots, work, root, expected, archive} = __CONFIG__
  const errors = [], captures = []
  const equal = (a,b,key) => {
    if (JSON.stringify(a)!==JSON.stringify(b)) throw Error(key+' '+JSON.stringify({a,b}).slice(0,500))
  }
  page.on('pageerror', error => errors.push(String(error)))
  page.on('console', m => { if (/hydration.*mismatch/i.test(m.text()) || m.type()==='error') errors.push(m.text()) })
  const size = height => page.setViewportSize({width,height})
  await size(900)
  await page.emulateMedia({colorScheme:theme,reducedMotion:'reduce'})
  await page.goto(root+'/course/01-understanding-models/model-parameters-training',{waitUntil:'load'})
  await page.evaluate(()=>document.fonts.ready.then(()=>true))
  equal(await page.locator('html').evaluate(el=>el.classList.contains('dark')),theme==='dark','theme')
  const fit = async area => {
    equal(await page.evaluate(()=>document.documentElement.scrollWidth <= innerWidth),true,'page width')
    equal(await area.evaluate(el=>el.scrollWidth<=el.clientWidth+1),true,'element width')
  }
  const shot = async (box,label) => {
    const file = label+'-'+width+'.png'
    await size(2000)
    await box.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
    await box.screenshot({path:shots+'/'+file,animations:'disabled'})
    await size(900)
    captures.push(file)
  }
  const via = async (suffix,selector) => {
    await page.locator('main a[href$="'+suffix+'"]').first().click()
    await page.waitForURL('**/'+suffix)
    await page.locator(selector).waitFor()
  }
  const list = page.locator('details.source-list')
  const expand = async n => {
    await list.locator('summary span').filter({hasText:new RegExp('^'+n+' 条$')}).waitFor()
    equal(await list.evaluate(el=>el.open),false,'previous state cleared '+n+' '+page.url())
    await list.locator('summary').press('Enter')
    await list.locator('a').first().waitFor()
    equal(await list.locator('li').count(),n,'references')
    await fit(list)
  }
  const lab = page.locator('.parameter-lab')
  for (let i=0;i<4;i++) await lab.getByRole('button',{name:'训练一步',exact:true}).click()
  equal(await lab.locator('.metrics strong').allTextContents(),['4','1.875','0.0390625'],'first lesson')
  await expand(7)
  await via('choose-learning-route#rate-comparison','.compare-rates')
  await expand(7)
  equal(await list.locator('a').first().getAttribute('href'),'https://docs.nvidia.com/cuda/cuda-c-best-practices-guide/index.html','new page')
  const box = page.locator('.compare-rates')
  const next = box.getByRole('button',{name:'下一步',exact:true})
  const prev = box.getByRole('button',{name:'上一步',exact:true})
  const slider = box.locator('input')
  const check = async step => {
    equal(await slider.inputValue(),String(step),'step')
    equal(await prev.isDisabled(),step===0,'previous')
    equal(await next.isDisabled(),step===4,'next')
    equal(await box.locator('.values strong').allTextContents(),expected[step],'values')
    const ratios=await box.locator('.track').evaluateAll(tracks=>tracks.map(track=>{
      const a=track.getBoundingClientRect(), b=track.querySelector('i').getBoundingClientRect()
      return (b.left+b.width/2-a.left)/a.width
    }))
    for (let i=0;i<3;i++) equal(Math.abs(ratios[i]-(Number(expected[step][4*i+1])+10)/20)<.001,true,'axis '+step)
    await fit(box)
  }
  await check(0)
  for (let i=1;i<=4;i++) {await next.press('Enter');await check(i)}
  await shot(box,'rates')
  await prev.click()
  await check(3)
  await slider.press('ArrowLeft')
  await check(2)
  await box.getByRole('button',{name:'回到起点'}).click()
  await check(0)
  await via('one-parameter#first-log','#first-log')
  await expand(7)
  await shot(list,'references')
  const [download]=await Promise.all([page.waitForEvent('download'),page.locator('main a[href$="/'+archive+'"]').click()])
  equal(download.suggestedFilename(),archive,'archive')
  await download.saveAs(work+'/'+archive)
  await via('choose-learning-route#rate-comparison','.compare-rates')
  await check(0)
  await page.goto(root+'/course/16-multimodal/video-generation',{waitUntil:'load'})
  await expand(44)
  const field=list.locator('input')
  await field.fill('2204.03458V2')
  equal(await list.locator('a').allTextContents(),['Video Diffusion Models'],'URL filter')
  await field.fill('no-match-123456789')
  equal(await list.locator('li').count(),0,'no results')
  await list.getByRole('button',{name:'清除'}).click()
  equal(await field.evaluate(el=>el===document.activeElement),true,'return focus')
  equal(await list.locator('li').count(),44,'cleared')
  await field.fill('video diffusion models')
  await fit(list)
  await shot(list,'filter')
  await field.press('Escape')
  equal(await field.inputValue(),'','escape')
  await field.fill('2204.03458')
  await page.locator('.related-reading a[href$="/diffusion-transformer"]').first().click()
  await page.waitForURL('**/diffusion-transformer')
  await expand(24)
  equal(await field.inputValue(),'','filter reset')
  return {width,theme,captures,errors,checkedStates:15,sourceCounts:[7,7,7,44,24]}
}
