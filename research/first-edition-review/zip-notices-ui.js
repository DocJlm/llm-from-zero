async page=>{
  const {base,work,kind,targets,downloads}=__CONFIG__
  const errors=[],visits=[]
  const assert=(ok,message)=>{if(!ok)throw Error(JSON.stringify(message))}
  page.on('response',resp=>{if(resp.status()>=400)errors.push([resp.status(),resp.url()])})
  page.on('pageerror',error=>errors.push(error.message.slice(0,180)))
  page.on('console',item=>{
    if(item.type()==='error'||/hydration.*mismatch/i.test(item.text()))errors.push([item.text().slice(0,180),item.location().url,page.url()])
  })
  const id='lab-package-notices'
  const goal=base+'zh-cn/resources/#'+id
  const heading=page.locator('main #'+id)
  const hydrate=async()=>{await page.waitForFunction(()=>!!document.querySelector('#app')?.__vue_app__)}
  const fit=async()=>page.evaluate(()=>document.documentElement.scrollWidth<=document.documentElement.clientWidth+1)
  for(const width of [320,1280]){
    await page.setViewportSize({width,height:880})
    await page.emulateMedia({colorScheme:width===320?'dark':'light',reducedMotion:'reduce'})
    const routes=[]
    for(const path of targets){
      const r=await page.goto(base+path,{waitUntil:'domcontentloaded',timeout:45000})
      assert(r.ok(),path)
      await hydrate()
      const link=page.locator('main a[href$="/resources/#'+id+'"]')
      assert(await link.count()===1,{path,count:await link.count()})
      assert(await fit(),path+' overflow')
      await link.focus()
      await link.press('Enter')
      await page.waitForURL(goal,{timeout:8000})
      await heading.waitFor()
      await page.waitForFunction(selector=>{
        const y=document.querySelector(selector)?.getBoundingClientRect().top
        return y>20&&y<innerHeight-20
      },'main #'+id,{timeout:6000})
      const landed=await heading.evaluate(h=>Math.round(h.getBoundingClientRect().top))
      routes.push({path,landed})
    }
    await page.evaluate(()=>document.fonts.ready.then(()=>true))
    const section=page.locator('main details').filter({hasText:'两个安装文件同名'})
    const summary=section.locator('summary')
    await summary.focus()
    await summary.press('Enter')
    assert(await section.evaluate(d=>d.open&&d.innerText.includes('dist')&&d.innerText.includes('wheel SHA-256')),'details')
    await summary.press('Space')
    assert(!await section.evaluate(d=>d.open),'close')
    await heading.evaluate(h=>window.scrollBy({top:h.getBoundingClientRect().top-98,behavior:'instant'}))
    await page.waitForTimeout(200)
    const screenshot=kind+'-package-notices-'+width+'.png'
    await page.screenshot({path:work+'/'+screenshot})
    const saved=[]
    for(const item of downloads){
      const link=page.locator('main a[download="'+item.name+'"]')
      assert(await link.count()===1,item)
      await link.focus()
      const [dl]=await Promise.all([page.waitForEvent('download',{timeout:7500}),link.press('Enter')])
      assert(dl.suggestedFilename()===item.name&&dl.url()===base+'notices/'+item.file,{name:dl.suggestedFilename(),url:dl.url()})
      const file=kind+'-'+width+'-'+item.name
      await dl.saveAs(work+'/'+file)
      assert(!await dl.failure(),'download')
      assert(page.url()===goal,'navigation')
      saved.push(file)
    }
    assert(await fit(),width)
    const view=page.getByRole('link',{name:'实验包来源与许可查找表',exact:true})
    await view.focus()
    await view.press('Enter')
    await page.waitForURL(base+'notices/experiment-packages.txt')
    await page.waitForLoadState('load')
    const encoding=await page.evaluate(()=>document.characterSet)
    const text=await page.locator('body').innerText()
    assert(encoding==='UTF-8'&&text.includes('实验下载包来源与许可查找表'),{encoding,start:text.slice(0,50)})
    const count=text.split('\n◆ ').length-1
    assert(text.includes('shop-count-v1.zip')&&text.includes('SOURCE-LICENSE.txt')&&count===197,count)
    visits.push({width,screenshot,saved,routes,count,encoding})
  }
  return {visits,errors}
}
