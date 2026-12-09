async page=>{
  const {url,width,theme,work,out,code}=__CONFIG__
  const errors=[],layouts=[],linked=[],shots=[]
  const need=(ok,msg)=>{if(!ok)throw Error(width+' '+msg)}
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  await page.setViewportSize({width,height:920})
  await page.emulateMedia({colorScheme:theme,reducedMotion:'reduce'})
  await page.goto(url)
  const main=page.locator('main')
  await main.locator('#two-editors').waitFor()
  await page.evaluate(()=>document.fonts.ready.then(()=>true))
  const table=main.getByRole('table').filter({hasText:'甲原样重试'})
  const block=main.locator('div.language-python').filter({hasText:'save-a'})
  const snapshot=await main.ariaSnapshot()
  need(snapshot.includes('两个窗口都看到了修订')&&snapshot.includes('用安装包重放四次保存'),'snapshot')
  need(await page.evaluate(()=>document.documentElement.classList.contains('dark'))===(theme==='dark'),'theme')
  const cells=await table.locator('tbody tr').evaluateAll(rows=>rows.map(row=>[...row.cells].map(c=>c.textContent.trim())))
  need(JSON.stringify(cells)===JSON.stringify([
    ['甲第一次保存','save-a','先查原回执','写入修订 2'],
    ['甲原样重试','save-a','先查原回执','取回第一次的回执，仍是修订 2'],
    ['甲想顺手改字，沿用了旧编号','save-a','补记修订号','operation_conflict'],
    ['乙独立保存','save-b','补记修订号','revision_conflict']
  ]),'cells '+JSON.stringify(cells))
  for(const anchor of ['two-editors','save-replay']){
    await main.locator('a[href="#'+anchor+'"]:not(.header-anchor)').first().click()
    await page.waitForURL(url+'#'+anchor)
    linked.push(page.url())
    await main.locator('#'+anchor).waitFor()
  }
  const sub=await main.ariaSnapshot()
  need(sub.includes('two_edits.py'),'code reference')
  need((await block.locator('pre code').innerText()).trimEnd()===code.trimEnd(),'code text')
  // Intercept the clipboard argument in this isolated page, never touch the desktop clipboard.
  await page.evaluate(()=>{
    window.copiedListing=[]
    Object.defineProperty(navigator,'clipboard',{value:{writeText:async t=>{window.copiedListing.push(t)}}})
  })
  await block.locator('button.copy').click()
  const copied=await page.evaluate(()=>window.copiedListing)
  need(copied.length===1&&copied[0].trimEnd()===code.trimEnd(),'copied listing')
  for(let size=16;size<=22;size++){
    const metric=await table.evaluate((table,size)=>{
      const root=document.documentElement
      root.style.setProperty('--ev-doc-font-size',size+'px')
      const pre=[...document.querySelectorAll('main pre')].find(p=>p.textContent.includes('save-a'))
      const boxes=[table,pre].map(el=>{
        el.scrollLeft=el.scrollWidth
        const m={total:el.scrollWidth,visible:el.clientWidth,offset:el.scrollLeft,overflow:getComputedStyle(el).overflowX}
        el.scrollLeft=0
        return m
      })
      return {size,doc:root.scrollWidth,font:getComputedStyle(document.querySelector('main p')).fontSize,boxes}
    },size)
    need(metric.doc===width&&metric.font===size+'px'&&metric.boxes.every(m=>m.visible>0&&
      m.visible+m.offset>=m.total-1&&(m.total<=m.visible||['auto','scroll'].includes(m.overflow))),'layout '+JSON.stringify(metric))
    layouts.push(metric)
  }
  await page.evaluate(()=>document.documentElement.style.removeProperty('--ev-doc-font-size'))
  await table.evaluate(t=>t.scrollIntoView({block:'center',behavior:'instant'}))
  for(const edge of ['start','end']){
    const file=edge+'-'+width+'.png'
    await table.evaluate((t,k)=>t.scrollLeft=k==='start'?0:t.scrollWidth,edge)
    await table.screenshot({path:out+'/'+file,animations:'disabled'})
    shots.push(file)
    if(width>=1000&&await table.evaluate(t=>t.scrollWidth===t.clientWidth))break
  }
  const links=main.locator('a[href$="/assistant-workbook.zip"]')
  need(await links.count()===2,'archive links')
  const [download]=await Promise.all([page.waitForEvent('download'),links.last().click()])
  await download.saveAs(work+'/assistant-workbook.zip')
  return {width,theme,linked,layouts,shots,errors,cells,copyMatches:true,download:download.suggestedFilename(),
    browser:await page.evaluate(()=>navigator.userAgent)}
}
