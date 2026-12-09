async page => {
  const {root,width,theme,work,shots,questions}=__CONFIG__
  const captures=[],errors=[],views=[],files=[]
  const equal=(a,b,key)=>{
    if(JSON.stringify(a)!==JSON.stringify(b)) throw Error(key+' '+JSON.stringify([a,b]).slice(0,260))
  }
  page.on('pageerror',e=>errors.push(String(e)))
  page.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  const size=height=>page.setViewportSize({width,height})
  await size(900)
  await page.emulateMedia({colorScheme:theme,reducedMotion:'reduce'})
  const fit=async box=>{
    equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true,'page width')
    equal(await box.evaluate(el=>el.scrollWidth<=el.clientWidth+1),true,'area width')
  }
  const capture=async (box,kind)=>{
    const name=kind+'-'+width+'.png'
    await size(1750)
    await box.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
    await box.screenshot({path:shots+'/'+name,animations:'disabled'})
    await size(900)
    captures.push(name)
  }
  const references=async n=>{
    const box=page.locator('details.source-list')
    await box.locator('summary span').filter({hasText:new RegExp('^'+n+' 条$')}).waitFor()
    equal(await box.evaluate(el=>el.open),false,'new panel closed')
    await box.locator('summary').press('Enter')
    equal(await box.locator('li').count(),n,'links')
    await fit(box)
  }
  const download=async name=>{
    const [file]=await Promise.all([page.waitForEvent('download'),page.locator('main a[href$="/gpt-protocols.zip"]').click()])
    equal(file.suggestedFilename(),'gpt-protocols.zip','file')
    await file.saveAs(work+'/'+name)
    files.push(name)
  }
  await page.goto(root+'/papers/gpt-3',{waitUntil:'load'})
  await page.evaluate(()=>document.fonts.ready.then(()=>true))
  equal(await page.locator('html').evaluate(el=>el.classList.contains('dark')),theme==='dark','theme')
  await references(1)
  await page.locator('main a[href$="/gpt-early#mod7"]').click()
  await page.waitForURL(root+'/labs/gpt-early#mod7')
  const box=page.locator('.mod7')
  await box.waitFor()
  await references(5)
  const button=name=>box.getByRole('button',{name,exact:true})
  const kButtons=box.locator('[aria-label="演示条数"] button')
  const demos={clean:'原顺序',reverse:'整对倒序',rotate_y:'只移答案'}
  const select=box.locator('select')
  const scope=box.locator('.seeds')
  equal(await select.locator('option').count(),42,'test size')
  const verify=async (index,k,mode,guess=false)=>{
    equal(await select.inputValue(),String(index),'selected row')
    const q=questions[index], row=q.cases[mode+k]
    equal(await scope.count(),0,'answers hidden')
    const pairs=Array.from({length:k},(_,i)=>row.ids[i*2]+' → '+(row.ids[i*2+1]-7))
    equal(await box.locator('.pairs span').allTextContents(),pairs,'prompt')
    equal(await box.locator('.ask').innerText(),'输入 '+q.q+'，你猜输出几？','query')
    equal(await button('只移答案').isDisabled(),k<2,'rotate disabled')
    equal(await button('整对倒序').isDisabled(),k<2,'reverse disabled')
    if(guess) await box.locator('.guess button').nth(q.answer).press('Enter')
    else await button('直接看五次预测').click()
    await scope.waitFor()
    equal(await box.locator('.rule b').innerText(),String(q.answer),'answer key')
    if(guess) equal(await box.locator('.rule strong').innerText(),'猜对了','guess')
    equal(await scope.locator('strong').allTextContents(),row.answers.map(String),'five seeds')
    equal(await scope.locator('.hit').count(),row.answers.filter(a=>a===q.answer).length,'hit count')
    const normal=q.cases['clean'+k].answers
    if(mode!=='clean'){
      equal(await scope.locator('.was').allTextContents(),row.answers.map((a,i)=>a===normal[i]?'未改':'原选 '+normal[i]),'paired answers')
    }
    await fit(box)
    views.push([index+1,k,mode])
  }
  await verify(0,4,'clean',true)
  await capture(box,'first')
  await button('下一题').press('Enter')
  await verify(1,4,'clean')
  for(const mode of ['reverse','rotate_y']){
    await button(demos[mode]).click()
    await verify(1,4,mode)
  }
  await capture(box,'changed')
  for(const k of [0,1,2]){
    await kButtons.filter({hasText:String(k)}).click()
    await verify(1,k,'clean')
  }
  for(const mode of ['reverse','rotate_y']){
    await button(demos[mode]).click()
    await verify(1,2,mode)
  }
  await button('复位').click()
  equal(await button('上一题').isDisabled(),true,'first')
  equal(await select.inputValue(),'0','reset index')
  equal(await scope.count(),0,'reset answers')
  for(const index of (width===1280?Array.from({length:40},(_,i)=>i+2):[21,41])){
    await select.selectOption(String(index))
    await verify(index,4,'clean')
  }
  equal(await button('下一题').isDisabled(),true,'last')
  const preferences=page.getByRole('button',{name:'阅读设置',exact:true})
  await preferences.click()
  await page.locator('#reading-preferences input').first().press('End')
  await preferences.click()
  await fit(box)
  await capture(box,'large')
  await preferences.click()
  await page.locator('#reading-preferences').getByRole('button',{name:'恢复默认'}).click()
  await preferences.click()
  await download('early.zip')
  await page.goto(root+'/papers/gpt-oss',{waitUntil:'load'})
  await references(6)
  await page.locator('main a[href$="/gpt-oss#score-audit"]').click()
  await page.waitForURL(root+'/labs/gpt-oss#score-audit')
  await page.locator('#score-audit').waitFor()
  await references(5)
  equal((await page.locator('main').innerText()).includes('1/8'),true,'single box')
  await download('oss.zip')
  return {width,theme,captures,views,errors,files}
}
