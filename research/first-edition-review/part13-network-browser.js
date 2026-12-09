async page=>{
  const {root,out,width,theme,work}=__CONFIG__
  const errors=[],shots=[],copies=[],hits=[]
  const need=(good,why)=>{if(!good)throw Error(why)}
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  await page.setViewportSize({width,height:900})
  await page.emulateMedia({colorScheme:theme,reducedMotion:'reduce'})
  await page.addInitScript(()=>{
    window.writes=[]
    Object.defineProperty(navigator,'clipboard',{value:{writeText:async s=>{window.writes.push(s)}}})
  })
  await page.goto(root+'/')
  async function search(phrase,slug){
    const start=await page.evaluate(()=>performance.now())
    await page.getByRole('button',{name:'搜索教程'}).click()
    const box=page.locator('.VPLocalSearchBox')
    await box.locator('input[type=search]').fill(phrase)
    const a=box.locator('a.result[href*="/'+slug+'#"]').first()
    await a.waitFor({timeout:60000})
    const observed=await page.evaluate(start=>({
      untilResultMs:Math.round(performance.now()-start),
      resources:performance.getEntriesByType('resource')
        .filter(r=>r.name.includes('localSearchIndexroot'))
        .map(r=>({file:r.name.split('/').pop(),relativeStartMs:Math.round(r.startTime-start),
          durationMs:Math.round(r.duration),encoded:r.encodedBodySize,decoded:r.decodedBodySize}))
    }),start)
    const href=await a.getAttribute('href')
    await a.click()
    await page.waitForURL(new URL(href,root).href)
    await box.waitFor({state:'detached'})
    hits.push({phrase,href,...observed})
  }
  const main=page.locator('main')
  const copy=async (needle,title)=>{
    const listing=main.locator('div[class*="language-"]').filter({hasText:needle})
    await listing.waitFor()
    await page.evaluate(()=>document.fonts.ready.then(()=>true))
    const n=await page.evaluate(()=>window.writes.length)
    await listing.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
    need(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'page overflow '+title)
    if(title==='locate'||title==='loopback'){
      const file=title+'-'+width+'.png'
      await page.screenshot({path:out+'/'+file,animations:'disabled'})
      shots.push(file)
    }
    await listing.hover()
    await listing.locator('button.copy').click({timeout:6000})
    await page.waitForFunction(n=>window.writes.length===n+1,n,{timeout:5000})
    const actual=await page.evaluate(()=>window.writes.at(-1))
    need(actual.trim()===(await listing.locator('pre code').textContent()).trim(),title)
    copies.push({title,actual})
  }
  await search('装好了包却找不到画牛的功能','python-install-environments')
  await main.getByRole('link',{name:'同名文件排查'}).click()
  await page.waitForFunction(()=>decodeURIComponent(location.hash)==='#装好了包却找不到画牛的功能')
  await copy('from importlib.util import find_spec','locate')
  await copy('python.exe locate_package.py','diagnose')
  await search('先用一台电脑试出三种结果','model-service')
  await copy('test_loopback.py','loopback')
  await copy('probe.py --out','ready')
  await copy('probe.py --metrics','metrics')
  const pending=page.waitForEvent('download',{timeout:20000})
  await main.locator('a[href$="/inference-experiments.zip"]').first().click()
  const file=await pending
  need(file.suggestedFilename()==='inference-experiments.zip','download')
  await file.saveAs(work+'/reader.zip')
  return {width,theme,hits,errors,copies,shots}
}
