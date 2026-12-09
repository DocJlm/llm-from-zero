async page=>{
  const {entry,guide,width,theme,shots,work,records,paths}=__CONFIG__
  const errors=[],captures=[],files=[]
  const eq=(a,b,k)=>{if(JSON.stringify(a)!==JSON.stringify(b))throw Error(k+' '+JSON.stringify([a,b]).slice(0,500))}
  page.on('pageerror',e=>errors.push(String(e)))
  page.on('console',m=>{if(/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  const size=height=>page.setViewportSize({width,height})
  await size(900)
  await page.emulateMedia({colorScheme:theme,reducedMotion:'reduce'})
  await page.goto(entry+'#paragraph-coverage',{waitUntil:'load'})
  const box=page.locator('.para-coverage')
  await box.waitFor()
  await page.evaluate(()=>document.fonts.ready.then(()=>true))
  eq(await page.locator('html').evaluate(el=>el.classList.contains('dark')),theme==='dark','theme')
  const fit=async()=>{
    const spill=await page.evaluate(()=>document.documentElement.scrollWidth)
    if(spill>width)throw Error('page width '+spill)
  }
  const shot=async(node,label)=>{
    const name=label+'-'+width+'.png'
    await size(2400)
    await node.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
    await node.screenshot({path:shots+'/'+name,animations:'disabled'})
    await size(900)
    captures.push(name)
  }
  const split=box.getByLabel('题目范围'),paragraph=box.getByLabel('指定段号')
  const methods=['atomic','adjacent']
  const inspect=async(id,r)=>{
    const current=await box.evaluate(el=>({
      id:el.querySelectorAll('select')[1].value,
      text:el.querySelector('.quote').textContent,
      active:[...el.querySelectorAll('.usage')].map(row=>[row.dataset.query,...[...row.querySelectorAll('[data-found]')].map(n=>n.textContent)]),
      overflow:[el,...el.querySelectorAll('button,select,.quote')].filter(e=>e.scrollWidth>e.clientWidth+1).map(e=>e.tagName)
    }))
    eq(current,{id,text:records.paragraphs[id],active:r.uses[id],overflow:[]},'paragraph '+id)
  }
  let seen=0,changed=0,totals=0
  for(const s of ['all','development','confirmation']){
    const r=records.scopes[s]
    await split.selectOption(s)
    for(const k of ['once_anywhere','hits','complete','mean_coverage']){
      await box.locator('[data-unit='+k+']').click()
      eq(await box.locator('[data-method]').allTextContents(),methods.map(m=>r.numbers[m][k]),'scope '+k)
      totals++
      await fit()
      if(s==='all'&&k==='hits')await shot(box,'uses')
    }
    eq(await paragraph.locator('option').allTextContents(),Object.keys(r.uses).sort(),'paragraph list')
    for(const id of Object.keys(r.uses)){
      await paragraph.selectOption(id)
      await inspect(id,r)
      seen++
    }
    eq(await box.locator('[data-change]').count(),r.changes.length,'changed rows')
    for(const c of r.changes){
      const button=box.locator('[data-change="'+c.key+'"]')
      eq(await button.locator('span').last().textContent(),c.counts,'before/after')
      await button.click()
      await inspect(c.id,r)
      changed++
    }
  }
  await box.getByRole('button',{name:'复位',exact:true}).press('Enter')
  eq(await split.inputValue(),'all','reset scope')
  eq(await paragraph.inputValue(),'p01a:r2:c2','reset paragraph')
  eq(await box.locator('[data-unit=once_anywhere]').getAttribute('aria-pressed'),'true','reset metric')
  const selection=page.locator('[data-assistant-mode=selection]')
  const slider=selection.getByRole('slider')
  let positions=0
  for(const [qid,values] of Object.entries(records.steps)){
    await selection.locator('select').first().selectOption(qid)
    for(const k of methods){
      await selection.locator('select').last().selectOption(k)
      for(let i=0;i<=6;i++){
        await slider.press(i?'ArrowRight':'Home')
        const result=await selection.evaluate(el=>{
          const text=sel=>el.querySelector(sel).textContent.trim()
          return {position:el.querySelector('input').value,items:parseInt(text('[data-value=items]')),
            bytes:parseInt(text('[data-value=bytes]')),cost:text('.ar-cost').replace(/\s+/g,''),
            coverage:text('[data-value=coverage]'),decisionCount:el.querySelectorAll('.ar-decisions li').length}
        })
        eq(result,values[k][i],qid+' '+k+' '+i)
        if(qid==='P01-comparison'&&k==='adjacent'&&i===3)await shot(selection,'limits')
        positions++
      }
      await fit()
    }
  }
  const ledger=page.locator('[data-assistant-mode=states]')
  eq(await ledger.locator('[data-value]').allTextContents(),['936','4','6'],'ledger')
  for(const [key,n] of Object.entries({accepted:2,failed:2,not_attempted:932,rank_busy:0})){
    await ledger.locator('select').nth(1).selectOption(key)
    eq(await ledger.locator('.ar-filter-count').textContent(),'当前筛选显示 '+n+' 项，完整分母仍是 936。模型质量：未取得结果。','filter')
    await fit()
  }
  const follow=async(url,fragment)=>{
    await page.locator('a[href$="'+url.split('/').at(-1)+fragment+'"]').first().click()
    await page.waitForURL(url+fragment)
    await page.locator(fragment).waitFor()
    await fit()
  }
  await follow(guide,'#paragraph-reader')
  for(const name of paths){
    const [dl]=await Promise.all([page.waitForEvent('download'),page.locator('a[href$="/'+name+'"]').first().click()])
    eq(dl.suggestedFilename(),name,'archive')
    await dl.saveAs(work+'/'+name)
    files.push(name)
  }
  await follow(entry,'#paragraph-coverage')
  return {width,theme,errors,captures,files,seen,changed,totals,positions,ledgerFilters:4}
}
