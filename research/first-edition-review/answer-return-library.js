async page=>{
  const {root}=__CONFIG__
  const slug='labs/preserve-edits',url=root+'/'+slug,library=root+'/reading'
  const next=root+'/course/16-multimodal/flow-matching'
  const record=u=>'llm0-reading-bookmark:'+new URL(u).pathname
  const saved=u=>page.evaluate(key=>JSON.parse(localStorage.getItem(key)),record(u))
  const errors=[],requests=[]
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  await page.emulateMedia({reducedMotion:'reduce'})
  await page.setViewportSize({width:390,height:844})
  await page.goto(url+'.html?from=reading')
  const star=page.getByRole('button',{name:'收藏本篇',exact:true})
  await star.waitFor()
  await page.waitForTimeout(700)
  await star.press('Enter')
  await page.getByRole('button',{name:'已收藏',exact:true}).waitFor()
  const box=page.locator('main .vp-doc h1 ~ details').first()
  await box.locator('summary').press('Enter')
  const para=box.locator(':scope > p').nth(20)
  const measure=()=>para.evaluate(el=>{
    const r=el.getBoundingClientRect()
    return {text:el.textContent.trim(),top:r.top,height:r.height,open:el.parentElement.open}
  })
  await para.evaluate(el=>{
    const r=el.getBoundingClientRect()
    scrollBy({top:r.top+r.height/2-128,behavior:'instant'})
  })
  await page.waitForTimeout(550)
  const before=await measure(), stored=await saved(url)
  await page.goto(library)
  const item=page.locator('main .saved-item')
  await item.locator('a').press('Enter')
  await page.waitForURL(url)
  await para.waitFor()
  await page.waitForTimeout(800)
  const after=await measure(),fraction=(128-before.top)/before.height
  const pressed=await page.locator('.reading-toolbar [aria-pressed]').getAttribute('aria-pressed')
  await page.goto(library)
  await item.locator('button').press('Enter')
  await page.locator('.library-status').filter({hasText:'已移除收藏'}).waitFor()
  await page.reload()
  const recent=page.locator('main .reading-library ol a')
  await recent.waitFor()
  const preserved=await saved(url)
  const favorite={same:before.text===after.text,excerpt:before.text.slice(0,20),
    open:after.open,pressed,fraction,delta:Math.abs(after.top+fraction*after.height-128),
    remaining:await item.count(),recent:await recent.getAttribute('href'),
    summary:await page.locator('main .reading-library ol small').textContent(),
    sameStamp:!!stored.position.inside&&stored.position.inside.stamp===preserved.position?.inside?.stamp}
  // Throttle the linked page, then scroll the still-visible old page after pushState.
  let release
  const hold=new Promise(r=>{release=r})
  await page.route('**/assets/zh-cn_course_16-multimodal_flow-matching.md.*.js',async route=>{
    requests.push(new URL(route.request().url()).pathname)
    await hold
    await route.continue()
  })
  await page.evaluate(({key,path})=>{
    localStorage.setItem(key,JSON.stringify({version:1,path,title:'旧版像素记录',scrollY:333,progress:1,updatedAt:1}))
  },{key:record(next),path:new URL(next).pathname})
  await page.goto(url,{waitUntil:'domcontentloaded'})
  await para.waitFor()
  await page.waitForTimeout(800)
  const target=await page.evaluate(async path=>{
    document.querySelector('main a[href="'+path+'"]').click()
    for(let n=0;n<30&&location.pathname!==path;n++)await new Promise(r=>requestAnimationFrame(r))
    if(location.pathname!==path)throw Error('new url missing')
    scrollBy({top:280,behavior:'instant'})
    return scrollY
  },new URL(next).pathname)
  await page.waitForTimeout(500)
  const old=await saved(url),pending=await saved(next)
  const stillOld=await page.locator('main h1').textContent()
  release()
  await page.waitForFunction(()=>document.querySelectorAll('main .flow-lab').length===6)
  await page.waitForTimeout(850)
  const finalY=await page.evaluate(()=>scrollY)
  return {errors,favorite,delay:{requests,stillOld,target,oldY:old.scrollY,pendingY:pending.scrollY,
    pendingTitle:pending.title,finalY,finalHeading:await page.locator('main h1').textContent()}}
}
