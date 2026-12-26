async page=>{
  const {base,pages}=__CONFIG__
  const runs=[],errors=[]
  const check=(ok,label)=>{if(!ok)throw Error(label)}
  const library=base+'zh-cn/reading'
  const wait=async p=>{
    await p.locator('main h1').waitFor()
    await p.getByRole('button',{name:'阅读设置',exact:true}).waitFor()
    await p.evaluate(()=>document.fonts.ready.then(()=>true))
  }
  for(const [width,path,percent] of [[320,pages[0],37],[1440,pages[1],59]]){
    const ctx=await page.context().browser().newContext({
      viewport:{width,height:900},colorScheme:width===320?'dark':'light',reducedMotion:'reduce'})
    try{
      const p=await ctx.newPage()
      p.on('pageerror',e=>errors.push(e.message.slice(0,140)))
      p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text().slice(0,140))})
      const url=new URL(path,base).href
      await p.goto(url)
      await wait(p)
      const add=p.getByRole('button',{name:'收藏本篇',exact:true})
      const saved=p.getByRole('button',{name:'已收藏',exact:true})
      await add.press('Enter')
      await saved.waitFor()
      check(await saved.getAttribute('aria-pressed')==='true','not marked')
      await p.evaluate(at=>scrollTo({top:(document.documentElement.scrollHeight-innerHeight)*at/100,behavior:'instant'}),percent)
      await p.waitForFunction(at=>document.querySelector('.reading-progress')?.getAttribute('aria-label').includes('进度 '+at+'%'),percent)
      const offset=await p.evaluate(()=>scrollY)
      check(offset>0,'no scroll')
      await p.goto(library)
      await wait(p)
      const row=p.locator('.reading-library .saved-item')
      const resume=p.locator('.reading-library ol li')
      await row.waitFor()
      await resume.waitFor()
      await p.reload()
      await wait(p)
      check(new URL(await row.locator('a').getAttribute('href'),base).href===url,'wrong saved route')
      check(new URL(await resume.locator('a').getAttribute('href'),base).href===url,'wrong recent route')
      check((await resume.locator('small').innerText()).includes(percent+'%'),'wrong percentage')
      await resume.locator('a').click()
      await p.waitForURL(url)
      await wait(p)
      await p.waitForFunction(y=>Math.abs(scrollY-y)<=1,offset,{timeout:9000})
      await saved.waitFor()
      const restored=await p.evaluate(()=>scrollY)
      check(Math.abs(offset-restored)<=1,'scroll drift')
      await p.goto(library)
      await wait(p)
      await row.locator('button').press('Enter')
      await row.waitFor({state:'detached'})
      await p.reload()
      await wait(p)
      await resume.waitFor()
      check(await row.count()===0,'removed item returned')
      await resume.locator('a').click()
      await p.waitForURL(url)
      await wait(p)
      await add.waitFor()
      check(await add.getAttribute('aria-pressed')==='false','still marked')
      check(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'overflow')
      runs.push({width,path,percent,offset,restored,removed:true,recentRetained:true})
    }finally{
      await ctx.close()
    }
  }
  return {runs,errors}
}
