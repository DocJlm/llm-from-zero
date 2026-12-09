async page=>{
  const {root,width,theme,out,work,cases}=__CONFIG__
  const errors=[],shots=[],seen=[]
  page.on('pageerror',e=>errors.push(String(e)))
  page.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  const check=(ok,why)=>{if(!ok)throw Error(why+' '+page.url())}
  await page.setViewportSize({width,height:870})
  await page.emulateMedia({colorScheme:theme,reducedMotion:'reduce'})
  await page.goto(root+'/course/03-math-ml/data-splits-and-generalization')
  await page.locator('main a[href*="document-splits#try-splits"]').first().click()
  await page.waitForURL(root+'/labs/document-splits#try-splits')
  const desk=page.locator('main .split-desk')
  const slider=desk.locator('input')
  await slider.waitFor()
  await page.evaluate(()=>document.fonts.ready.then(()=>true))
  const inspect=async n=>{
    const r=cases[n-1]
    await page.waitForFunction(n=>document.querySelector('.split-desk label b')?.textContent===String(n),n)
    const state=await desk.evaluate(el=>({
      width:document.documentElement.scrollWidth<=innerWidth,
      overflow:[el,...el.querySelectorAll('label,button,div')].filter(x=>x.scrollWidth>x.clientWidth+1).map(x=>x.className),
      train:[...el.querySelectorAll('.train span')].map(s=>s.textContent),
      rule:el.querySelector('.rule').textContent,
      count:el.querySelector('.selection span b').textContent,
      buttons:[...el.querySelectorAll('button[aria-pressed="true"]')].map(b=>b.textContent),
      status:el.querySelector('[role=status]').textContent,
      checks:[...el.querySelectorAll('.check')].map(x=>x.textContent.replace(/\s/g,'')),
      dark:document.documentElement.classList.contains('dark')
    }))
    check(state.dark===(theme==='dark')&&state.width&&!state.overflow.length,'layout '+n+JSON.stringify(state))
    check(String(r.correct)===state.count&&JSON.stringify(r.train)===JSON.stringify(state.train),'counts '+n)
    check(state.rule.includes(r.shared.join('、')||'无')&&state.rule.includes('未见时猜 '+r.fallback),'rule '+n)
    check(state.status.includes('回退 '+(4-r.shared.length)+' 段')&&state.status.includes('答对 '+r.correct+' 段'),'status '+n)
    check(JSON.stringify(state.buttons)===JSON.stringify([2,4,15,49].includes(n)?['第 '+n+' 种']:[]),'pressed '+n)
    const expected=r.checks.map(x=>x.id+(x.lookup?'查表':'回退')+'预测'+x.guess+'实际'+x.truth+(x.correct?'✓答对':'×答错'))
    check(JSON.stringify(expected)===JSON.stringify(state.checks),'predictions '+n+' '+JSON.stringify(state.checks))
    seen.push(n)
  }
  const screenshot=async key=>{
    const name=key+'-'+width+'.png'
    await page.setViewportSize({width,height:1600})
    await desk.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
    await desk.screenshot({path:out+'/'+name,animations:'disabled'})
    shots.push(name)
    await page.setViewportSize({width,height:870})
  }
  await inspect(2)
  await screenshot('fallback')
  await slider.press('Home')
  for(let n=1;n<=70;n++){
    if(n>1)await slider.press('ArrowRight')
    await inspect(n)
  }
  for(const n of [49,15,2,4]){
    await desk.getByRole('button',{name:'第 '+n+' 种',exact:true}).click()
    await inspect(n)
  }
  await screenshot('changed')
  const settings=page.getByRole('button',{name:'阅读设置',exact:true})
  await settings.click()
  await page.locator('#reading-preferences input').first().press('End')
  await settings.click()
  await desk.getByRole('button',{name:'第 49 种',exact:true}).press('Enter')
  await inspect(49)
  await screenshot('largest')
  await settings.click()
  await page.locator('#reading-preferences').getByRole('button',{name:'恢复默认'}).click()
  await settings.click()
  const qa=page.locator('main details.check-question')
  check(await qa.count()===3,'question count')
  for(const item of await qa.all()){
    await item.locator('summary').press('Enter')
    check(await item.evaluate(el=>el.open&&el.querySelector('p')?.textContent.length>20),'answer')
  }
  const link=page.locator('main a[href$="/math-ml-v1.zip"]').first()
  const pending=page.waitForEvent('download',{timeout:15000})
  await link.click()
  const download=await pending
  await download.saveAs(work+'/reader-'+width+'.zip')
  await page.locator('main a[href$="/classification-metrics-and-thresholds"]').first().click()
  await page.waitForURL(root+'/course/03-math-ml/classification-metrics-and-thresholds')
  check(await page.locator('main').getByText('阈值必须在 [0, 1] 内',{exact:false}).count()>0,'updated snippet')
  return {width,theme,errors,shots,seen,download:download.suggestedFilename(),url:page.url()}
}
