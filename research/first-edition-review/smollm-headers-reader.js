async page => {
  const {width,theme,root,work,shots,archive}=__CONFIG__
  const captures=[],errors=[],measurements=[]
  const size=height=>page.setViewportSize({width,height})
  const assert=(v,message)=>{if(!v)throw Error(message+' '+page.url())}
  page.on('pageerror',e=>errors.push(String(e)))
  page.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  await size(900)
  await page.emulateMedia({colorScheme:theme,reducedMotion:'reduce'})
  const check=async (target,n)=>{
    await page.waitForURL(root+target)
    await page.locator('main h1').waitFor()
    const panel=page.locator('.source-list')
    await panel.locator('summary span').filter({hasText:new RegExp('^'+n+' 条$')}).waitFor()
    assert(!await panel.evaluate(el=>el.open),'retained source state')
    await panel.locator('summary').press('Enter')
    assert(await panel.locator('li').count()===n,'source count')
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'page overflow')
  }
  const table=async (name,marker,items)=>{
    const region=page.getByRole('region',{name:/宽表可横向滚动/}).filter({hasText:marker}).first()
    await region.waitFor()
    const settings=page.getByRole('button',{name:'阅读设置',exact:true})
    const resize=async font=>{
      await settings.click()
      const panel=page.locator('#reading-preferences')
      const slider=panel.locator('input').first()
      if(font===17) await panel.getByRole('button',{name:'恢复默认'}).click()
      else await slider.press('End')
      assert(await slider.inputValue()===String(font),'reader font')
      await settings.click()
      await page.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done(true)))))
    }
    for(const font of [17,22]){
      await resize(font)
      await region.focus()
      assert(await region.evaluate(el=>el===document.activeElement),'focus')
      const state=await region.evaluate(el=>{
        const cells=[...el.querySelectorAll('td')]
        const split=cells.filter(cell=>{
          const range=document.createRange()
          range.selectNodeContents(cell)
          const tops=new Set([...range.getClientRects()].map(r=>Math.round(r.top)))
          return tops.size>1 || cell.scrollWidth>cell.clientWidth+1
        })
        return {broken:split.map(x=>x.textContent),count:cells.length,
          viewport:el.clientWidth,full:el.scrollWidth,body:document.documentElement.scrollWidth,
          cellFont:getComputedStyle(cells[0]).fontSize}
      })
      assert(state.count===items && !state.broken.length && state.body<=width,'cell bounds '+JSON.stringify(state))
      if(state.full>state.viewport+2){
        await region.press('ArrowRight')
        await page.waitForFunction(()=>document.activeElement.scrollLeft>0,null,{timeout:3000})
      }
      const reached=await region.evaluate(el=>{
        el.scrollLeft=el.scrollWidth
        const last=el.querySelector('tr:last-child td:last-child')
        return last.getBoundingClientRect().right<=el.getBoundingClientRect().right+1
      })
      assert(reached,'last column')
      measurements.push({name,font,...state})
      await region.evaluate(el=>{el.scrollLeft=0})
    }
    await resize(17)
    const file=name+'-'+width+'.png'
    await size(1400)
    await region.evaluate(el=>{el.scrollIntoView({block:'center',behavior:'instant'});el.scrollLeft=el.scrollWidth})
    await region.screenshot({path:shots+'/'+file,animations:'disabled'})
    await size(900)
    captures.push(file)
  }
  await page.goto(root+'/models/smollm#weight-files',{waitUntil:'load'})
  await page.evaluate(()=>document.fonts.ready.then(()=>true))
  assert(await page.locator('html').evaluate(el=>el.classList.contains('dark'))===(theme==='dark'),'theme')
  await check('/models/smollm#weight-files',9)
  await page.locator('#weight-files').waitFor()
  const input=page.locator('.source-list input')
  await input.fill('a07cc9a0')
  assert(await page.locator('.source-list li').count()===1,'commit search')
  await table('smollm','5.728',20)
  await page.locator('main a[href$="count-model-parameters#stored-elements"]').first().click()
  await check('/labs/count-model-parameters#stored-elements',4)
  await table('storage','95,592,502',10)
  const [file]=await Promise.all([page.waitForEvent('download'),page.locator('main a[href$="/'+archive+'"]').click()])
  assert(file.suggestedFilename()===archive,'zip filename')
  await file.saveAs(work+'/'+archive)
  await page.locator('.related-reading a[href$="/checkpoint-observer"]').click()
  await check('/labs/checkpoint-observer',5)
  await table('nll','−12.6496',15)
  await page.goto(root+'/papers/smollm-training',{waitUntil:'load'})
  await check('/papers/smollm-training',4)
  assert((await page.locator('main').innerText()).includes('870 − 4 = 866'),'packed sample targets')
  await page.locator('main a[href$="/capability-project"]').first().click()
  await page.waitForURL(root+'/labs/capability-project')
  await page.locator('main #pair-reader').waitFor()
  return {width,theme,captures,errors,measurements}
}
