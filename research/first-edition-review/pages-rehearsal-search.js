async page=>{
  const {root,width,theme}=__CONFIG__
  const errors=[],hits=[]
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  await page.setViewportSize({width,height:865})
  await page.emulateMedia({colorScheme:theme,reducedMotion:'reduce'})
  await page.goto(root+'/')
  for(const [query,slug,body] of [['把脚本名换回','command-line-and-config','show_args.py'],['只认文档编号','document-splits','70 种分法']]){
    await page.getByRole('button',{name:'搜索教程'}).click()
    const search=page.locator('.VPLocalSearchBox')
    await search.locator('input[type=search]').fill(query)
    const hit=search.locator('a.result[href*="/'+slug+'#"]').first()
    await hit.waitFor({timeout:60000})
    const href=await hit.getAttribute('href')
    const title=await hit.innerText()
    await hit.click()
    await page.waitForURL(new URL(href,root).href)
    await search.waitFor({state:'detached'})
    await page.locator('main').getByText(body,{exact:false}).first().waitFor()
    if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth))throw Error('overflow')
    hits.push({query,href,title})
  }
  await page.locator('#split-number').press('End')
  await page.waitForFunction(()=>document.querySelector('.split-desk label b')?.textContent==='70')
  return {width,theme,hits,errors}
}
