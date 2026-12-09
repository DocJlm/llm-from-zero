async page=>{
  const {root,width,theme}=__CONFIG__
  const errors=[],hits=[]
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  await page.setViewportSize({width,height:850})
  await page.emulateMedia({colorScheme:theme,reducedMotion:'reduce'})
  const chapter=root+'/course/02-computer-python/exceptions-and-debugging'
  const phrase='断言已关闭'
  for(const query of [phrase,'四项检查通过']){
    await page.goto(root+'/')
    await page.getByRole('button',{name:'搜索教程'}).click()
    const search=page.locator('.VPLocalSearchBox')
    await search.locator('input[type=search]').fill(query)
    const result=search.locator('a.result[href*="/exceptions-and-debugging#"]').first()
    await result.waitFor({timeout:60000})
    const href=await result.getAttribute('href')
    if(!decodeURIComponent(href).includes('#没有报错的程序'))throw Error('unexpected target '+href)
    await result.click()
    await page.waitForURL(new URL(href,root).href)
    await search.waitFor({state:'detached'})
    const block=page.locator('main pre code').filter({hasText:phrase})
    await block.waitFor()
    const text=await block.textContent()
    if(!text.includes('if not __debug__:') || !text.includes('raise RuntimeError('))throw Error('missing guard')
    const assertions=(text.match(/^assert /gm)||[]).length
    if(assertions!==4||!page.url().startsWith(chapter+'#'))throw Error('missing checks')
    if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth))throw Error('page overflow')
    hits.push({query,href,assertions})
  }
  return {width,theme,hits,errors}
}
