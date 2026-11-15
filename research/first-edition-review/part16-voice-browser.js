async page => {
  const base='http://127.0.0.1:4267/llm-from-zero/zh-cn/course/16-multimodal/speech-generation-dialogue'
  const states=[], pages=[], events=[], errors=[]
  page.on('pageerror',error=>errors.push(error.message))
  const options=loc=>loc.locator('option').evaluateAll(items=>items.map(x=>x.value))
  for(const width of [390,1280]){
    await page.setViewportSize({width,height:850})
    await page.goto(base)
    await page.waitForFunction(()=>document.querySelector('#app')?.__vue_app__?.config.globalProperties.$frontmatter.order===1610)
    const doc=page.locator('.vp-doc'), panel=doc.locator('.kokoro-playback')
    const [material,speed]=await panel.getByRole('combobox').all()
    const play=panel.getByRole('button',{name:'播放本轮'}),stop=panel.getByRole('button',{name:'打断本轮'})
    const output=panel.locator('.output'), progress=panel.locator('progress')
    const next=async text=>{await output.getByText(text,{exact:true}).waitFor({timeout:30000})}
    const steps=async ()=>({state:await output.innerText(),clock:await progress.evaluate(e=>e.value)})
    const link=doc.getByRole('link',{name:'语音生成与打断实验包',exact:true})
    if(await link.count()!==1)throw Error('missing ZIP')
    if(width===390){
      const [file]=await Promise.all([page.waitForEvent('download'),link.click()])
      await file.saveAs(ARTIFACT_DIR+'/speech-generation.zip')
    }
    const folds=doc.locator('details')
    const count=await folds.count()
    for(const fold of await folds.all()){
      const toggle=fold.locator('summary').first()
      if(await fold.getAttribute('open')!==null)await toggle.press('Enter')
      await toggle.press('Enter')
      if(await fold.getAttribute('open')===null || await fold.innerText()===await toggle.innerText())throw Error('exercise remained closed')
      await toggle.press('Enter')
    }
    for(const id of await options(material)){
      await material.selectOption(id)
      for(const value of await options(speed)){
        await speed.selectOption(value)
        const entry={width,id,speed:Number(value)}
        const detail=panel.locator('.long-script')
        if(await detail.count()){
          await detail.locator('summary').press('Enter')
          entry.text=await detail.locator('p').innerText()
          await detail.locator('summary').press('Enter')
        }else entry.text=await panel.locator('.source-text').innerText()
        if(await play.count()){
          entry.dimensions=await panel.locator('.dimensions').innerText()
          const transcript=panel.locator('.transcription')
          await transcript.locator('summary').press('Enter')
          entry.transcript=await transcript.locator('p').first().innerText()
          await transcript.locator('summary').press('Enter')
          entry.media=await panel.locator('a[download]').evaluate(async el=>{
            const response=await fetch(el.href)
            if(!response.ok)throw Error('HTTP '+response.status)
            const bytes=await response.arrayBuffer()
            const hash=await crypto.subtle.digest('SHA-256',bytes)
            const context=new OfflineAudioContext(1,1,24000)
            const buf=await context.decodeAudioData(bytes)
            return {file:new URL(el.href).pathname.split('/').pop(),sha256:[...new Uint8Array(hash)].map(n=>n.toString(16).padStart(2,'0')).join(''),samples:buf.length,rate:buf.sampleRate,channels:buf.numberOfChannels}
          })
        }else entry.reason=await panel.locator('.blocked').innerText()
        if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1))throw Error('horizontal overflow '+id)
        states.push(entry)
      }
    }
    await material.selectOption('T11')
    await panel.getByRole('slider').press('Home')
    await play.click();await next('已排入播放')
    await page.waitForFunction(()=>document.querySelector('.kokoro-playback progress').value>0.12)
    await stop.click();await next('本轮已停止')
    const stopped=await steps()
    await page.waitForTimeout(240)
    if(stopped.clock!==(await steps()).clock || stopped.clock<=0)throw Error('interrupted clock')
    events.push({width,action:'interrupt long audio',...stopped})
    await material.selectOption('E05');await speed.selectOption('1.2')
    const url=await panel.locator('a[download]').getAttribute('href')
    let release,intercepted
    const gate=new Promise(resolve=>{release=resolve})
    const received=new Promise(resolve=>{intercepted=resolve})
    const handler=async route=>{intercepted();await gate;await route.continue().catch(()=>{})}
    await page.route('**/'+url.split('/').pop(),handler)
    await play.click();await received
    await stop.click();release()
    await next('本轮已停止')
    await page.unroute('**/'+url.split('/').pop(),handler)
    await page.waitForTimeout(180)
    const cancelled=await steps()
    if(cancelled.clock!==0 || !cancelled.state.includes('已排入 0 块'))throw Error('late enqueue')
    events.push({width,action:'interrupt pending fetch',...cancelled})
    await play.click();await next('已排入播放');await next('本轮已播完')
    const ended=await steps()
    if(ended.clock!==3.525)throw Error('did not reach final sample')
    events.push({width,action:'new play completes',...ended})
    if(await doc.locator('.katex-error').count())throw Error('broken math')
    pages.push({width,order:1610,math:await doc.locator('.katex').count(),folds:count})
    await page.locator('.pager-link.next').click()
    await page.waitForFunction(()=>document.querySelector('#app')?.__vue_app__?.config.globalProperties.$frontmatter.order===1611)
  }
  await page.goto(base.replace('speech-generation-dialogue','audio-inputs'))
  const companion=page.locator('.vp-doc').getByRole('link',{name:'声音输入与转写实验包',exact:true})
  const [download]=await Promise.all([page.waitForEvent('download'),companion.click()])
  await download.saveAs(ARTIFACT_DIR+'/speech-clock.zip')
  if(errors.length)throw Error(JSON.stringify(errors))
  return {states,pages,events,errors}
}
