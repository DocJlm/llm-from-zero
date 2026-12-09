async page=>{
  const {root,width,out}=__CONFIG__
  const errors=[],requests=[]
  page.on('pageerror',e=>errors.push(String(e)))
  page.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  page.on('request',r=>{if(r.url().includes('localSearchIndexroot'))requests.push(r.url())})
  await page.setViewportSize({width,height:830})
  await page.emulateMedia({reducedMotion:'reduce',colorScheme:'light'})
  await page.goto(root+'/')
  const open=page.getByRole('button',{name:'搜索教程'})
  await open.waitFor()
  const panel=page.locator('.VPLocalSearchBox'),field=panel.locator('input[type=search]')
  const client=await page.context().newCDPSession(page)
  const rule={urlPattern:'',latency:120,downloadThroughput:500000,uploadThroughput:125000}
  const apply=matchedNetworkConditions=>client.send('Network.emulateNetworkConditionsByRule',
    {offline:false,matchedNetworkConditions})
  await client.send('Network.enable')
  const {ruleIds}=await apply([rule])
  const start=await page.evaluate(()=>performance.now())
  const query='只认文档编号'
  let observations
  try{
    await open.click()
    await field.fill('GPU显存')
    await page.waitForTimeout(800)
    const pending=await panel.innerText()
    await page.screenshot({path:out+'/loading.png',animations:'disabled'})
    await field.press('Escape')
    await panel.waitFor({state:'detached'})
    await open.click()
    await field.fill(query)
    const changed=await page.evaluate(()=>performance.now())
    const hit=panel.locator('a.result.selected[href*="/document-splits#"]')
    await hit.waitFor({timeout:60000})
    const end=await page.evaluate(()=>performance.now())
    const target=await hit.getAttribute('href')
    const [resource]=await page.evaluate(()=>performance.getEntriesByType('resource')
      .filter(r=>r.name.includes('localSearchIndexroot')).map(r=>({
        file:r.name.split('/').pop(),start:r.startTime,end:r.responseEnd,duration:r.duration,
        encoded:r.encodedBodySize,decoded:r.decodedBodySize})))
    if(requests.length!==1||!resource||changed>=resource.end||resource.start<start||
       resource.duration<resource.encoded/rule.downloadThroughput*850)throw Error(JSON.stringify({requests,resource,changed,start}))
    await page.screenshot({path:out+'/result.png',animations:'disabled'})
    observations={width,rule,matchedRules:ruleIds.length,query,pending,requests:requests.length,
      resource,openAt:start,changeAt:changed,hitAt:end,totalMs:end-start,target}
  }finally{
    await apply([])
    await client.detach()
  }
  await field.press('Enter')
  await panel.waitFor({state:'detached'})
  await page.waitForURL(new URL(observations.target,root).href)
  await page.locator('#split-number').press('End')
  await page.waitForFunction(()=>document.querySelector('.split-desk label b')?.textContent==='70')
  const opened=await page.evaluate(()=>({hash:decodeURIComponent(location.hash),width:document.documentElement.scrollWidth,
    value:document.querySelector('.split-desk label b').textContent}))
  return {...observations,opened,errors}
}
