async page=>{
  const errors=[],queries=[]
  page.on('pageerror',e=>errors.push(String(e)))
  page.on('console',m=>{if(m.type()==='error')errors.push(m.text())})
  await page.setViewportSize({width:360,height:800})
  const box=page.locator('.VPLocalSearchBox')
  const input=box.locator('input[type=search]')
  const results=box.locator('a.result')
  const button=page.getByRole('button',{name:'搜索教程'})
  const query=async (q,absent=false)=>{
    const start=Date.now()
    if(!await input.isVisible())await button.click()
    await input.fill(q)
    if(absent)await box.locator('.no-results').filter({hasText:q}).waitFor()
    else await results.first().waitFor({timeout:60000})
    await page.waitForTimeout(450)
    const targets=await results.evaluateAll(nodes=>nodes.map(el=>el.getAttribute('href')))
    if(absent!==!targets.length)throw Error('wrong result state '+q)
    queries.push({q,msIncludingSettle:Date.now()-start,targets})
    return targets
  }
  const close=async()=>{await input.press('Escape');await box.waitFor({state:'detached'})}
  const mixed=await query('GPU显存')
  await query('zzzzzzzznosuchbooksection227',true)
  await close()
  const hot=await query('GPU显存')
  await close()
  await page.waitForTimeout(31000)
  const expired=await query('GPU显存')
  if([hot,expired].some(x=>JSON.stringify(x)!==JSON.stringify(mixed)))throw Error('changed mixed search')
  await query('zzzzzzzznosuchbooksection227',true)
  const chinese=await query('单个注意力')
  const match=chinese.find(h=>h.includes('/cache-allocation#'))
  if(!match)throw Error('missing page for attention')
  await results.nth(chinese.indexOf(match)).click()
  await box.waitFor({state:'detached'})
  await page.waitForURL(new URL(match,page.url()).href)
  await page.locator('main').getByText('PagedAttention单个注意力',{exact:false}).first().waitFor()
  const loads=await page.evaluate(()=>performance.getEntriesByType('resource').filter(r=>r.name.includes('localSearchIndexroot')).length)
  if(loads!==1||errors.length)throw Error(JSON.stringify({errors,loads}))
  return {width:360,waitMs:31000,queries,loads,errors,url:page.url()}
}
