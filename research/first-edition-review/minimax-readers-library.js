async page=>{
  const {root,width,theme,out}=__CONFIG__
  const errors=[],shots=[],runs=[]
  const check=(v,s)=>{if(!v)throw Error(s+' '+page.url())}
  const setup=async p=>{
    p.on('pageerror',e=>errors.push(String(e)))
    p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
    await p.setViewportSize({width,height:900})
    await p.emulateMedia({colorScheme:theme,reducedMotion:'reduce'})
  }
  await setup(page)
  const second=await page.context().newPage()
  await setup(second)
  const library=second.locator('.reading-library')
  const capture=async(p,key)=>{
    const name=key+'-'+width+'.png'
    check(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'document too wide')
    await p.screenshot({path:out+'/'+name,animations:'disabled'})
    shots.push(name)
  }
  const visitLibrary=async p=>{
    await p.goto(root+'/reading')
    await p.locator('#saved-reading').waitFor()
  }
  await visitLibrary(second)
  check(!await library.locator('li').count(),'session should start blank')
  for(const [slug,query,anchor,pct] of [['minimax-h3','十秒为什么','frame-rule',63],['minimax-music3','模型卡上的','component-ledger',72]]){
    const url=root+'/papers/'+slug
    const link='a[href$="/papers/'+slug+'"]'
    await page.bringToFront()
    await page.goto(root+'/')
    const start=Date.now()
    await page.getByRole('button',{name:'搜索教程'}).click()
    const search=page.locator('.VPLocalSearchBox')
    await search.locator('input[type=search]').fill(query)
    const hit=search.locator('a.result[href*="/papers/'+slug+'"]').first()
    await hit.waitFor({timeout:60000})
    const firstHitMs=Date.now()-start
    const target=new URL(await hit.getAttribute('href'),page.url()).href
    check(target.split('#')[0]===url,'search destination '+target)
    await hit.scrollIntoViewIfNeeded()
    if(slug==='minimax-h3')await capture(page,'search')
    await hit.click()
    await page.waitForURL(target)
    const favorite=page.locator('.reading-toolbar button[aria-pressed]')
    await favorite.waitFor()
    await page.evaluate(()=>document.fonts.ready.then(()=>true))
    check(await favorite.getAttribute('aria-pressed')==='false','wrong initial state')
    await favorite.click()
    const saved=library.locator('ul '+link),recent=library.locator('ol '+link)
    await saved.waitFor()
    const title=await saved.innerText()
    const heading=await page.locator('main h1').evaluate(el=>Array.from(el.childNodes).filter(n=>!n.classList?.contains('header-anchor')).map(n=>n.textContent).join('').trim())
    check(title===heading,'saved title '+JSON.stringify([title,heading]))
    await page.waitForTimeout(300)
    await page.evaluate(p=>scrollTo({top:Math.round((document.documentElement.scrollHeight-innerHeight)*p/100),behavior:'instant'}),pct)
    const position=await page.evaluate(()=>scrollY)
    const ring=page.locator('.reading-progress')
    await ring.waitFor()
    const marker=await ring.getAttribute('aria-label')
    check(marker.includes('进度 '+pct+'%'),'wrong progress '+marker)
    const row=recent.locator('..').locator('small')
    await row.filter({hasText:'位置 '+pct+'%'}).waitFor({timeout:5000})
    const description=await row.innerText()
    check(marker.includes(description.split(' · ')[0]),'wrong section '+description)
    if(slug==='minimax-music3')await capture(second,'library')
    await visitLibrary(page)
    await page.locator('.reading-library ol '+link).click()
    await page.waitForURL(url)
    const measure=async p=>{
      await p.locator('main h1').waitFor()
      await p.waitForTimeout(650)
      return p.evaluate(()=>scrollY)
    }
    const resume=await measure(page)
    check(Math.abs(position-resume)<=1,'same tab '+[position,resume])
    await saved.click()
    await second.waitForURL(url)
    const other=await measure(second)
    check(Math.abs(position-other)<=1,'second tab '+[position,other])
    await second.goto(url+'#'+anchor)
    const sectionY=await measure(second)
    const top=await second.locator('h2#'+anchor).evaluate(el=>el.getBoundingClientRect().top)
    check(Math.abs(sectionY-other)>200&&top>=0&&top<180,'section destination '+[sectionY,top])
    await visitLibrary(second)
    await saved.locator('..').getByRole('button').click()
    await saved.waitFor({state:'detached'})
    await page.locator('.reading-toolbar button[aria-pressed="false"]').waitFor()
    await second.reload()
    await second.locator('#saved-reading').waitFor()
    check(!await saved.count()&&await recent.count()===1,'remove only favorite')
    runs.push({slug,query,firstHitMs,target,title,marker,description,position,resume,other,anchor,sectionY,top})
  }
  await second.close()
  return {width,theme,errors,shots,runs}
}
