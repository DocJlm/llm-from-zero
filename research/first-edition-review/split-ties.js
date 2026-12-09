async page=>{
  const {root,width,theme,out,work,cases,listing}=__CONFIG__
  const errors=[],shots=[],seen=[]
  const need=(ok,msg)=>{if(!ok)throw Error(msg+' '+page.url())}
  const equal=(x,y)=>JSON.stringify(x)===JSON.stringify(y)
  page.on('pageerror',e=>errors.push(String(e)))
  page.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  await page.setViewportSize({width,height:880})
  await page.emulateMedia({colorScheme:theme,reducedMotion:'reduce'})
  const course=root+'/course/03-math-ml/data-splits-and-generalization'
  const lab=root+'/labs/document-splits'
  await page.goto(course)
  const main=page.locator('main')
  await main.locator('a[href*="document-splits#tie-rule"]').first().click()
  await page.waitForURL(lab+'#tie-rule')
  await main.locator('#tie-rule').waitFor()
  const desk=main.locator('.split-desk')
  await desk.waitFor()
  await page.evaluate(()=>document.fonts.ready.then(()=>true))
  const number=desk.getByRole('slider')
  const radio=n=>desk.getByRole('radio',{name:'平票猜 '+n,exact:true})
  const preset=n=>desk.getByRole('button',{name:'第 '+n+' 种',exact:true})
  const inspect=async (n,tie)=>{
    const r=cases[tie][n-1]
    const data=await desk.evaluate(el=>{
      const nodes=s=>[...el.querySelectorAll(s)]
      const values=s=>nodes(s).map(x=>x.textContent.trim())
      const text=s=>el.querySelector(s).textContent.trim()
      return {
        dark:document.documentElement.classList.contains('dark'),
        overflow:document.documentElement.scrollWidth>innerWidth||[el,...nodes('label,button,div')].some(x=>x.scrollWidth>x.clientWidth+1),
        targets:nodes('button,.tie label').every(x=>x.getBoundingClientRect().height>=43.9),
        value:el.querySelector('input[type=range]').value,selected:text('.selection label b'),
        vote:nodes('input[type=radio]:checked').map(r=>r.value),
        counts:values('.votes b'),pressed:values('button[aria-pressed=true]'),
        train:values('.train span'),rule:text('.rule'),score:text('.selection span b'),
        checks:values('.check').map(s=>s.replace(/\s/g,'')),
        wrong:values('.miss .identity b'),status:text('[role=status]') }
    })
    const validate=(value,msg)=>need(value,msg+' '+n+' '+tie+' '+JSON.stringify(data))
    validate(data.dark===(theme==='dark')&&!data.overflow&&data.targets,'layout')
    validate(data.value===String(n)&&data.selected===String(n)&&equal(data.vote,[String(tie)]),'selection')
    validate(equal(data.pressed,[2,4,15,18,21,49].includes(n)?['第 '+n+' 种']:[]),'preset')
    const ones=r.train.filter(id=>'BC'.includes(id[0])).length
    validate(equal(data.train,r.train)&&equal(data.counts,[String(4-ones),String(ones)]),'training')
    validate(data.rule==='共有文档 '+(r.shared.join('、')||'无')+' · 未见时猜 '+r.fallback,'rule')
    validate(data.score===String(r.correct)&&equal(data.wrong,r.checks.filter(x=>!x.correct).map(x=>x.id)),'score')
    validate(equal(data.checks,r.checks.map(x=>x.id+(x.lookup?'查表':'回退')+'预测'+x.guess+'实际'+x.truth+(x.correct?'✓答对':'×答错'))),'rows')
    const misses=r.checks.filter(s=>!s.lookup)
    const extra=!misses.length?'四段都能查表':ones===2?misses.map(x=>x.id).join('、')+' 按平票规则猜 '+tie:'按多数猜 '+r.fallback
    validate(data.status.includes('第 '+n+' 种，查表 '+(4-misses.length)+' 段，回退 '+misses.length+' 段。共答对 '+r.correct+' 段。')&&data.status.includes(extra),'status')
    seen.push(n+70*tie)
  }
  const shot=async tag=>{
    const name=tag+'-'+width+'.png'
    await page.setViewportSize({width,height:1700})
    await desk.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
    await desk.screenshot({path:out+'/'+name,animations:'disabled'})
    shots.push(name)
    await page.setViewportSize({width,height:880})
  }
  await inspect(2,0)
  await radio(0).press('ArrowRight')
  need(await radio(1).isChecked(),'keyboard')
  await inspect(2,1)
  await shot('change')
  await preset(18).click()
  await inspect(18,1)
  await radio(1).press('ArrowLeft')
  await inspect(18,0)
  await preset(2).click()
  await inspect(2,0)
  await preset(21).press('Enter')
  await inspect(21,0)
  await radio(1).check()
  await inspect(21,1)
  for(const tie of [0,1]){
    await radio(tie).check()
    await number.press('Home')
    for(let i=1;i<=70;i++){
      if(i>1)await number.press('ArrowRight')
      await inspect(i,tie)
    }
  }
  const settings=page.getByRole('button',{name:'阅读设置',exact:true})
  await settings.click()
  await page.locator('#reading-preferences input').first().press('End')
  await settings.click()
  for(const n of [49,15,4,21,18,2]){
    await preset(n).click()
    await inspect(n,1)
  }
  await number.press('Home')
  await inspect(1,1)
  await shot('large')
  await settings.click()
  await page.locator('#reading-preferences').getByRole('button',{name:'恢复默认'}).click()
  await settings.click()
  const source=await main.locator('div.language-python pre code').innerText()
  need(source.trim()===listing.trim(),'Python code differs')
  const qa=main.locator('details.check-question')
  need(await qa.count()===3,'question count')
  for(const el of await qa.all()){
    await el.locator('summary').press('Enter')
    need(await el.evaluate(x=>x.open&&x.querySelector('p')?.textContent.length>20),'answer')
  }
  const pending=page.waitForEvent('download',{timeout:15000})
  await main.locator('a[href$="/math-ml-v1.zip"]').first().click()
  const download=await pending
  await download.saveAs(work+'/reader.zip')
  await page.reload()
  await desk.waitFor()
  await inspect(2,0)
  return {width,theme,seen,errors,shots,download:download.suggestedFilename(),browser:await page.evaluate(()=>navigator.userAgent)}
}
