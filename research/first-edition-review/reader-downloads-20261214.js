async page => {
  const {base,work,release,original,current} = __CONFIG__
  const errors=[], checks=[], originIconEvents=[]
  const rootIcon=new URL('/favicon.ico',base).href
  const need=(ok,what)=>{if(!ok) throw new Error(what)}
  page.on('pageerror',e=>errors.push(e.message.slice(0,120)))
  page.on('console',m=>{
    if(m.type()!=='error' && !/hydration.*mismatch/i.test(m.text()))return
    const url=m.location().url
    const record=[url,m.text().slice(0,160)]
    if(url===rootIcon && m.text().includes('404'))originIconEvents.push(record)
    else errors.push(record)
  })
  page.on('response',r=>{if(r.status()>=400)errors.push([r.status(),r.url()])})
  const content=page.locator('main')
  const versions=base+'notices/reader-versions.txt'
  const url=base+'zh-cn/resources/#lab-package-revisions'
  const lab=base+'zh-cn/labs/capability-project'
  const ready=async()=>{
    await content.waitFor()
    await page.evaluate(()=>document.fonts.ready.then(()=>true))
    await page.waitForFunction(()=>!!document.querySelector('#app')?.__vue_app__)
    need(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'page overflow')
  }
  for(const width of [320,1280]){
    await page.setViewportSize({width,height:880})
    await page.emulateMedia({colorScheme:width===320?'dark':'light',reducedMotion:'reduce'})
    await page.goto(url,{waitUntil:'domcontentloaded'})
    await ready()
    const link=content.getByRole('link',{name:'实验包版本对照表', exact:true})
    need(await link.count()===1,'version table link')
    await link.scrollIntoViewIfNeeded()
    const href=new URL(await link.getAttribute('href'),url).href
    need(href===versions,'local table address')
    const [resp] = await Promise.all([page.waitForResponse(versions),link.click()])
    await page.waitForURL(versions)
    const text=await page.locator('body').innerText()
    need(resp.ok() && text.includes('实验下载版本对照') && text.includes(original) && text.includes(current),'visible hashes')
    const count=text.split('\n').filter(row=>row.startsWith('labs/') && row.endsWith('.zip')).length
    need(count===16,'table entries')
    await page.goBack({waitUntil:'domcontentloaded'})
    await ready()
    await content.getByRole('link',{name:'第 1708 节的配对程序',exact:true}).click()
    await page.waitForURL(lab)
    await content.getByText('结果里的',{exact:false}).first().waitFor()
    await ready()
    const body=await content.innerText()
    need(body.includes(original.slice(0,12)) && body.includes(current.slice(0,12)),'visible revision labels')
    const external=await content.locator('a[href$="/capability-project-v2.zip"]').evaluateAll(links=>links.map(a=>a.href))
    need(external.length===2 && external.every(v=>v===release),'release targets')
    const zip=content.getByRole('link',{name:'配对练习补充包',exact:true})
    const [download]=await Promise.all([page.waitForEvent('download',{timeout:20000}),zip.click()])
    need(download.suggestedFilename()==='answer-pairs.zip','download filename')
    await download.saveAs(work+'/answer-pairs-'+width+'.zip')
    need(!(await download.failure()),'download failed')
    const note=content.getByText('结果里的',{exact:false}).first()
    await note.scrollIntoViewIfNeeded()
    await note.screenshot({path:work+'/versions-'+width+'.png',animations:'disabled'})
    checks.push({width,count,release_links:external.length,download:download.suggestedFilename()})
  }
  const icon=await page.locator('head link[rel="icon"]').first().getAttribute('href')
  need(new URL(icon,lab).href===base+'favicon.svg','site icon location')
  const status=(await page.request.get(base+'favicon.svg')).status()
  need(status===200,'site icon status')
  return {checks,errors,originIconEvents,siteIconStatus:status}
}
