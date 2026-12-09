async page=>{
  const {entry,guide,width,theme,shots,work,records,paths}=__CONFIG__
  const errors=[],captures=[],files=[]
  const eq=(a,b,k)=>{if(JSON.stringify(a)!==JSON.stringify(b))throw Error(k+' '+JSON.stringify([a,b]).slice(0,600))}
  page.on('pageerror',e=>errors.push(String(e)))
  page.on('console',m=>{if(/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  const size=height=>page.setViewportSize({width,height})
  await size(900)
  await page.emulateMedia({colorScheme:theme,reducedMotion:'reduce'})
  await page.goto(entry+'#claim-edits',{waitUntil:'load'})
  const box=page.locator('.claim-edits')
  await box.waitFor()
  await page.evaluate(()=>document.fonts.ready.then(()=>true))
  eq(await page.locator('html').evaluate(el=>el.classList.contains('dark')),theme==='dark','theme')
  const fit=async()=>{
    const spill=await page.evaluate(()=>document.documentElement.scrollWidth)
    if(spill>width)throw Error('page width '+spill)
  }
  const shot=async(label)=>{
    const name=label+'-'+width+'.png'
    await size(2300)
    await box.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
    await box.screenshot({path:shots+'/'+name,animations:'disabled'})
    await size(900)
    captures.push(name)
  }
  let predictions=0,legacy=0,denominators=0
  const labels={matched:'数值相符',mismatch:'数值不符',not_checked:'没有检查项'}
  const oldNames={matched:'声明数值相符',mismatch:'声明数值不符',not_checked:'没有数值探针'}
  const select=box.locator('select')
  for(const r of records.examples){
    await select.selectOption(r.example)
    eq(await box.locator('.feedback').count(),0,'hidden feedback')
    eq(await box.locator('.sentence').textContent(),r.text,'text')
    eq(await box.locator('.values code').allTextContents(),r.checks.map(x=>JSON.stringify(x.expected)),'expected values')
    for(const key of Object.keys(labels)){
      await box.locator('[data-guess='+key+']').click()
      eq(await box.locator('.feedback strong').textContent(),(key===r.numeric_status?'预测一致':'再看检查项')+' · '+labels[r.numeric_status],'feedback')
      eq(await box.locator('.mismatch code').allTextContents(),r.checks.filter(q=>!q.matched).map(q=>JSON.stringify(q.actual)),'source')
      const over=await box.evaluate(el=>[el,...el.querySelectorAll('select,code,.sentence,button')].filter(n=>n.scrollWidth>n.clientWidth+1).map(n=>n.tagName))
      eq(over,[],'width '+r.example)
      await fit()
      if(key===r.numeric_status&&['wrong_text_number','wrong_probe','fix_probe_only'].includes(r.example))await shot(r.example)
      predictions++
    }
  }
  await box.getByRole('button',{name:'复位',exact:true}).press('Enter')
  eq(await select.inputValue(),'wrong_text_number','reset')
  eq(await box.locator('.feedback').count(),0,'reset feedback')
  const old=page.locator('[data-reporting-mode=claims]')
  for(const r of records.claims){
    await old.locator('select').selectOption(r.id)
    eq(await old.locator('.rr-review').count(),0,'review reset')
    eq(await old.locator('.rr-claim').textContent(),r.text,'original')
    eq(await old.locator('.rr-probes li').count(),r.checks.length,'probe count')
    eq(await old.locator('[data-value=numeric-status]').textContent(),oldNames[r.numeric_status],'old machine status')
    await old.getByRole('button',{name:'展开作者讲评'}).click()
    await old.locator('.rr-review').waitFor()
    await fit()
    legacy++
  }
  const denominator=page.locator('[data-reporting-mode=denominators]')
  for(const r of records.tables){
    await denominator.locator('select').first().selectOption(r.split)
    await denominator.locator('select').last().selectOption(r.metric)
    eq(await denominator.locator('dd').allTextContents(),r.expected,'denominator '+r.split+' '+r.metric)
    await fit()
    denominators++
  }
  const follow=async(url,fragment)=>{
    await page.locator('a[href$="'+url.split('/').at(-1)+fragment+'"]').first().click()
    await page.waitForURL(url+fragment)
    await page.locator(fragment).waitFor()
    await fit()
  }
  await follow(guide,'#edits-reader')
  for(const name of paths){
    const [dl]=await Promise.all([page.waitForEvent('download'),page.locator('a[href$="/'+name+'"]').first().click()])
    eq(dl.suggestedFilename(),name,'archive')
    await dl.saveAs(work+'/'+name)
    files.push(name)
  }
  await follow(entry,'#claim-edits')
  return {width,theme,errors,captures,files,predictions,legacy,denominators}
}
