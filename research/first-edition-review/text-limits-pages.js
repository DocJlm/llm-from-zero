async page=>{
  const {intro,url,width,theme,code,cmd,out,work}=__CONFIG__
  const errors=[],layouts=[],linked=[],shots=[]
  const need=(ok,msg)=>{if(!ok)throw Error(width+' '+msg)}
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  await page.setViewportSize({width,height:920})
  await page.emulateMedia({colorScheme:theme,reducedMotion:'reduce'})
  const main=page.locator('main')
  async function check(anchor,example,match,table){
    await main.locator('#'+anchor).waitFor()
    await page.evaluate(()=>document.fonts.ready.then(()=>true))
    const block=main.locator('pre code').filter({hasText:match})
    need((await block.innerText()).trimEnd()===example,'listing '+anchor)
    for(let size=16;size<=22;size++){
      const m=await block.evaluate((el,{size,table})=>{
        const root=document.documentElement
        root.style.setProperty('--ev-doc-font-size',size+'px')
        const target=el.closest('pre')
        const boxes=[target]
        if(table)boxes.push([...document.querySelectorAll('main table')].find(t=>t.textContent.includes('码点、码元、字节')))
        const metrics=boxes.map(b=>{
          b.scrollLeft=b.scrollWidth
          const info={total:b.scrollWidth,visible:b.clientWidth,offset:b.scrollLeft,overflow:getComputedStyle(b).overflowX}
          b.scrollLeft=0
          return info
        })
        return {size,doc:root.scrollWidth,font:getComputedStyle(document.querySelector('main p')).fontSize,boxes:metrics}
      },{size,table})
      need(m.doc===width&&m.font===size+'px'&&m.boxes.every(b=>b.visible>0&&b.visible+b.offset>=b.total-1&&
        (b.total<=b.visible||['auto','scroll'].includes(b.overflow))),'layout '+JSON.stringify(m))
      if(table)need(m.boxes[1].total===m.boxes[1].visible,'table width '+JSON.stringify(m))
      layouts.push({anchor,...m})
    }
    await page.evaluate(()=>document.documentElement.style.removeProperty('--ev-doc-font-size'))
  }
  async function follow(target){
    const hash=target.split('#')[1]
    await main.locator('a[href$="#'+hash+'"]:not(.header-anchor)').first().click()
    await page.waitForURL(target)
    await main.locator('#'+hash).waitFor()
    linked.push(page.url())
  }
  await page.goto(intro+'#utf16-units')
  await main.locator('#utf16-units').waitFor()
  need((await main.ariaSnapshot()).includes('为什么标题写满一半就停了'),'intro text')
  need(await page.evaluate(()=>document.documentElement.classList.contains('dark'))===(theme==='dark'),'theme')
  const table=main.getByRole('table').filter({hasText:'码点、码元、字节'})
  const cells=await table.locator('tbody tr').evaluateAll(rows=>rows.map(row=>[...row.cells].map(c=>c.textContent.trim())))
  need(JSON.stringify(cells)===JSON.stringify([
    ['我学AI🙂','5、6、12'],['80 个 🙂','80、160、320'],
    ['159 个学加一个 🙂','160、161、481'],['160 个 🙂','160、320、640']
  ]),'cells '+JSON.stringify(cells))
  await check('utf16-units',code,'utf-16-le',true)
  await table.evaluate(t=>t.scrollIntoView({block:'center',behavior:'instant'}))
  const file='compact-'+width+'.png'
  await table.screenshot({path:out+'/'+file,animations:'disabled'})
  shots.push(file)
  await follow(url+'#title-budget')
  need((await main.ariaSnapshot()).includes('试一次刚好写满的标题'),'exercise text')
  await check('title-budget',cmd,"print('学' * 159",false)
  const links=main.locator('a[href$="/assistant-workbook.zip"]')
  need(await links.count()===2,'archive links')
  const [download]=await Promise.all([page.waitForEvent('download'),links.last().click()])
  await download.saveAs(work+'/assistant-workbook.zip')
  await follow(intro+'#utf16-units')
  return {width,theme,linked,layouts,shots,errors,cells,listings:true,download:download.suggestedFilename(),
    browser:await page.evaluate(()=>navigator.userAgent)}
}
