async page=>{
  const {entry,guide,width,theme,shots,work,trace,paths}=__CONFIG__
  const errors=[],captures=[],files=[],states=[]
  const eq=(a,b,k)=>{if(JSON.stringify(a)!==JSON.stringify(b))throw Error(k+' '+JSON.stringify([a,b]).slice(0,360))}
  page.on('pageerror',e=>errors.push(String(e)))
  page.on('console',m=>{if(/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  const size=height=>page.setViewportSize({width,height})
  await size(900)
  await page.emulateMedia({colorScheme:theme,reducedMotion:'reduce'})
  await page.goto(entry+'#cpu-pair',{waitUntil:'load'})
  const box=page.locator('.pair-trace')
  await box.waitFor()
  await page.evaluate(()=>document.fonts.ready.then(()=>true))
  eq(await page.locator('html').evaluate(el=>el.classList.contains('dark')),theme==='dark','theme')
  const fit=async()=>{
    const spill=await page.evaluate(()=>document.documentElement.scrollWidth)
    if(spill>width)throw Error('page width '+spill)
  }
  const shot=async(label)=>{
    const name=label+'-'+width+'.png'
    await size(1800)
    await box.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
    await box.screenshot({path:shots+'/'+name,animations:'disabled'})
    await size(900)
    captures.push(name)
  }
  const step=box.getByLabel('保存位置'), rank=box.getByLabel('进程'), mode=box.getByLabel('怎样继续抽样')
  await box.locator('summary').click()
  for(const r of trace.records){
    await step.selectOption(String(r.step))
    for(const s of r.samples){
      await rank.selectOption(String(s.rank))
      for(const key of ['restored','reset']){
        await mode.selectOption(key)
        const cells=async n=>box.locator('.line').nth(n).locator('span').allTextContents()
        eq(await cells(1),s.restored.map(p=>p.join(' · ')),'reference')
        eq(await cells(2),s[key].map(p=>p.join(' · ')),'selection')
        eq(await box.locator('.verdict strong').textContent(),key==='reset'?'回到了第 1 步的起点':'两批起点都对得上','feedback')
        eq(await box.locator('.audit code').allTextContents(),[r.continuous_sha256,r.other_sha256],'files')
        eq(await box.locator('.audit strong').textContent(),'文件摘要'+(r.step===2?'相同':'不同')+'，状态 9 / 9 项相同','state')
        eq(await box.locator('.verdict div').textContent(),r.step===2?'对照的是连续训练第 3 步实际读到的窗口。':'第 4 步后只抽样，未执行第 5 步更新。','scope')
        await fit()
        const over=await box.evaluate(el=>[el,...el.querySelectorAll('select,.line span,code')].filter(e=>e.scrollWidth>e.clientWidth+1).map(e=>e.tagName))
        eq(over,[],'overflow')
        if(r.step===2&&s.rank===1&&key==='reset')await shot('reset')
        if(r.step===4&&s.rank===0&&key==='restored')await shot('continuation')
        states.push([r.step,s.rank,key])
      }
    }
  }
  await box.getByRole('button',{name:'复位'}).press('Enter')
  eq(await box.locator('select').evaluateAll(els=>els.map(e=>e.value)),['2','0','restored'],'reset')
  const follow=async(url,fragment)=>{
    await page.locator('a[href$="'+url.split('/').at(-1)+fragment+'"]').first().click()
    await page.waitForURL(url+fragment)
    await page.locator(fragment).waitFor()
    await fit()
  }
  await follow(guide,'#cpu-pair-reader')
  for(const name of paths){
    const [dl]=await Promise.all([page.waitForEvent('download'),page.locator('a[href$="/'+name+'"]').first().click()])
    eq(dl.suggestedFilename(),name,'archive')
    await dl.saveAs(work+'/'+name)
    files.push(name)
  }
  await follow(entry,'#cpu-pair')
  await follow(entry.replace('small-language-model-project','linking-results-runs-and-resources'),'#required-files')
  return {width,theme,errors,captures,files,states}
}
