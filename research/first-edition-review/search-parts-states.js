async page=>{
  const {root,width,out,fail}=__CONFIG__
  const errors=[],expected=[],shots=[],requests=[]
  const pattern='**/*localSearchIndexroot*.js'
  let injecting=false,aborted=0
  page.on('pageerror',e=>errors.push(String(e)))
  page.on('console',m=>{
    if(m.type()!=='error'&&!/hydration.*mismatch/i.test(m.text()))return
    if(injecting&&(/ERR_INTERNET_DISCONNECTED/.test(m.text())||m.text().startsWith('全文搜索索引加载失败'))){
      expected.push(m.text().split(' TypeError')[0].slice(0,100))
    }else errors.push(m.text())
  })
  page.on('request',r=>{if(r.url().includes('localSearchIndexroot'))requests.push(r.url())})
  const need=(ok,why)=>{if(!ok)throw Error(why)}
  await page.setViewportSize({width,height:830})
  await page.emulateMedia({colorScheme:fail?'dark':'light',reducedMotion:'reduce'})
  await page.goto(root+'/')
  const open=page.getByRole('button',{name:'搜索教程'})
  const box=page.locator('.VPLocalSearchBox'),field=box.locator('input[type=search]')
  const status=box.getByRole('status')
  const clock=()=>page.evaluate(()=>performance.now())
  async function snap(tag){
    const name=tag+'-'+width+'.png'
    await page.screenshot({path:out+'/'+name,animations:'disabled'})
    shots.push(name)
  }
  const checkStatus=async text=>{
    await status.filter({hasText:text}).waitFor({timeout:12000})
    const rect=await status.boundingBox()
    need(rect&&rect.x>=0&&rect.x+rect.width<=width,'status clipped')
    need(await box.locator('a.result,.no-results').count()===0,'list during loading')
    return {text:await status.innerText(),rect}
  }
  const query='只认文档编号'
  const enter=async()=>{
    const target=box.locator('a.result.selected[href*="/document-splits#"]')
    await target.waitFor({timeout:60000})
    const hitAt=await clock()
    await status.waitFor({state:'detached'})
    need(await field.inputValue()===query,'wrong query')
    return {hitAt,href:await target.getAttribute('href')}
  }
  await open.waitFor()
  let observations
  if(fail){
    injecting=true
    await page.route(pattern,async route=>{aborted++;await route.abort('internetdisconnected')})
    await open.click()
    await field.fill(query)
    const message=await checkStatus('未能加载全文索引')
    await snap('error')
    await field.press('Escape')
    await box.waitFor({state:'detached'})
    await page.unroute(pattern)
    injecting=false
    await page.reload()
    await open.click()
    await field.waitFor()
    const restored=await field.inputValue()
    need(restored===query,'session did not restore the query')
    observations={message,aborted,restored,...await enter()}
    need(aborted===1&&requests.length===2&&expected.some(s=>s.includes('全文搜索索引加载失败')),'failure was not isolated')
  }else{
    const client=await page.context().newCDPSession(page)
    const rule={urlPattern:'',latency:120,downloadThroughput:500000,uploadThroughput:125000}
    const apply=matchedNetworkConditions=>client.send('Network.emulateNetworkConditionsByRule',
      {offline:false,matchedNetworkConditions})
    await client.send('Network.enable')
    const {ruleIds}=await apply([rule])
    const start=await clock()
    try{
      await open.click()
      await field.fill('GPU显存')
      await page.waitForTimeout(800)
      const pending=await checkStatus('正在加载全文索引')
      await snap('loading')
      await field.press('Escape')
      await box.waitFor({state:'detached'})
      await open.click()
      await field.fill(query)
      const changed=await clock()
      const reopened=await checkStatus('正在加载全文索引')
      const hit=await enter()
      const [resource]=await page.evaluate(()=>performance.getEntriesByType('resource')
        .filter(r=>r.name.includes('localSearchIndexroot')).map(r=>({
          file:r.name.split('/').pop(),start:r.startTime,end:r.responseEnd,duration:r.duration,
          encoded:r.encodedBodySize,decoded:r.decodedBodySize})))
      const files=await page.evaluate(()=>performance.getEntriesByType('resource')
        .filter(r=>r.name.includes('/assets/search/')).map(r=>({
          name:r.name.split('/llm-from-zero/').pop(),start:r.startTime,end:r.responseEnd,
          encoded:r.encodedBodySize,decoded:r.decodedBodySize})))
      need(files.length>0&&files.some(f=>f.end>changed),'missing groups')
      need(ruleIds.length===1&&requests.length===1&&resource&&resource.start>=start&&
        resource.duration>=resource.encoded/rule.downloadThroughput*850,'throttle ineffective '+JSON.stringify(resource))
      await snap('ready')
      observations={rule,pending,reopened,resource,files,start,changed,...hit,totalMs:hit.hitAt-start}
    }finally{
      await apply([])
      await client.detach()
    }
  }
  await field.press('Enter')
  await box.waitFor({state:'detached'})
  await page.waitForURL(new URL(observations.href,root).href)
  await page.locator('#split-number').press('End')
  await page.waitForFunction(()=>document.querySelector('.split-desk label b')?.textContent==='70')
  const value=await page.locator('.split-desk label b').innerText()
  await open.click()
  await field.fill('zzzzzzzznosuchbooksection227')
  await box.locator('.no-results').filter({hasText:'zzzzzzzznosuchbooksection227'}).waitFor()
  need(await status.count()===0&&await box.locator('a.result').count()===0,'no-results collision')
  await field.press('Escape')
  return {width,fail,query,...observations,requests:requests.length,value,noResults:true,errors,expected,shots}
}
