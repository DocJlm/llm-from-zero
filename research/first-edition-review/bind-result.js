async page=>{
  const {url,width,theme,code,expected,work,out}=__CONFIG__
  const errors=[],shots=[],linked=[],layouts=[]
  const need=(ok,msg)=>{if(!ok)throw Error(width+' '+msg)}
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  await page.setViewportSize({width,height:920})
  await page.emulateMedia({colorScheme:theme,reducedMotion:'reduce'})
  const main=page.locator('main')
  for(const id of ['bind-result','bind-replay']){
    await page.goto(url+'#'+id)
    const heading=main.locator('#'+id)
    await heading.waitFor()
    await page.evaluate(()=>document.fonts.ready.then(()=>true))
    const snapshot=await main.ariaSnapshot()
    need(snapshot.includes('查到哪条就读哪条')&&snapshot.includes('只改候选版本')&&snapshot.includes('follow_record.py'),'headings')
    need(await page.evaluate(()=>document.documentElement.classList.contains('dark'))===(theme==='dark'),'theme')
    await page.waitForFunction(id=>{
      const b=document.getElementById(id).getBoundingClientRect()
      return b.y>=0&&b.bottom<innerHeight
    },id,{timeout:10000})
    linked.push(page.url())
  }
  const table=main.getByRole('table').filter({hasText:'W02 查'})
  const cells=await table.locator('tbody tr').evaluateAll(rows=>rows.map(row=>[...row.cells].map(c=>c.textContent.trim())))
  need(cells.length===3,'table rows')
  const block=main.locator('div.language-python').filter({hasText:'def next_args(messages)'})
  const result=main.locator('pre').filter({hasText:'原样 {'})
  need((await block.locator('pre code').innerText()).trimEnd()===code.trimEnd(),'listing')
  need((await result.locator('code').innerText()).trimEnd()===expected.trimEnd(),'output')
  await page.evaluate(()=>{
    window.capture=[]
    Object.defineProperty(navigator,'clipboard',{value:{writeText:async t=>{window.capture.push(t)}}})
  })
  await block.locator('button.copy').click()
  const copied=await page.evaluate(()=>window.capture)
  need(copied.length===1&&copied[0].trimEnd()===code.trimEnd(),'clipboard')
  for(let size=16;size<=22;size++){
    const m=await main.evaluate((el,size)=>{
      const root=document.documentElement
      root.style.setProperty('--ev-doc-font-size',size+'px')
      const boxes=[...el.querySelectorAll('table,pre')].filter(b=>(b.tagName==='TABLE'&&b.textContent.includes('W02 查'))||
        b.textContent.includes('原样 {')||
        b.textContent.includes('def next_args(messages)')).map(b=>{
          b.scrollLeft=b.scrollWidth
          const info={total:b.scrollWidth,visible:b.clientWidth,offset:b.scrollLeft,overflow:getComputedStyle(b).overflowX}
          b.scrollLeft=0
          return info
        })
      return {size,doc:root.scrollWidth,font:getComputedStyle(el.querySelector('p')).fontSize,boxes}
    },size)
    need(m.doc===width&&m.font===size+'px'&&m.boxes.length===3&&m.boxes.every(b=>b.visible>0&&
      b.visible+b.offset>=b.total-1&&(b.total<=b.visible||['auto','scroll'].includes(b.overflow))),'layout '+JSON.stringify(m))
    layouts.push(m)
  }
  await page.evaluate(()=>document.documentElement.style.removeProperty('--ev-doc-font-size'))
  await table.evaluate(t=>t.scrollIntoView({block:'center',behavior:'instant'}))
  const file='records-'+width+'.png'
  await page.screenshot({path:out+'/'+file,animations:'disabled'})
  shots.push(file)
  for(const name of ['assistant-workbook.zip']){
    const link=main.locator('a[href$="/'+name+'"]')
    need(await link.count()===1,'zip link')
    const [download]=await Promise.all([page.waitForEvent('download'),link.click()])
    need(download.suggestedFilename()===name,'download filename')
    await download.saveAs(work+'/'+name)
  }
  return {width,theme,cells,linked,layouts,shots,errors,copyMatches:true,output:expected.trimEnd().split('\n'),
    browser:await page.evaluate(()=>navigator.userAgent)}
}
