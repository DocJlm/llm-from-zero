async page => {
  const {base,folder,samples,expected} = __CONFIG__
  const context = await page.context().browser().newContext({
    viewport:{width:320,height:1000},hasTouch:true,locale:'zh-CN',reducedMotion:'reduce'
  })
  const p = await context.newPage()
  const errors=[],pictures=[],cases=[],runs=[]
  const check = (ok,...why) => {if(!ok)throw Error(JSON.stringify(why))}
  try {
    p.setDefaultTimeout(24000)
    p.on('pageerror',e=>errors.push(e.message.slice(0,150)))
    p.on('console',m=>{ if (m.type()==='error'||/hydration.*mismatch/i.test(m.text())) errors.push(m.text().slice(0,145)) })
    p.on('response',r=>{if(r.status()>=400)errors.push([r.status(),r.url().replace(base,'')])})
    await p.route('**/*',route=>{
      const req=route.request(), url=req.url()
      if(req.method()!=='GET'||(/^https?:/.test(url)&&!url.startsWith(base))||/\.(flac|wav)(\?|$)/i.test(url)){
        errors.push([req.method(),url.slice(0,100)])
        return route.abort()
      }
      return route.continue()
    })
    const url = base+'zh-cn/course/16-multimodal/speech-generation-dialogue#speech-clock'
    const panel=p.locator('.kokoro-playback')
    const button=name=>panel.getByRole('button',{name,exact:true})
    const material=panel.locator('select').nth(0)
    const speed=panel.locator('select').nth(1)
    const seek=panel.locator('input.position')
    const status=panel.getByRole('status')
    const until=async text=>status.filter({hasText:text}).waitFor({state:'visible'})
    const which=async (id,n)=>{await material.selectOption(id);await speed.selectOption(String(n))}
    for(const width of [320,390,768,1280]){
      await p.setViewportSize({width,height:1000})
      await p.goto('about:blank')
      const resp=await p.goto(url,{waitUntil:'domcontentloaded'})
      check(resp.ok(),width)
      await p.waitForFunction(()=>!!document.querySelector('#app')?.__vue_app__)
      await p.evaluate(async w=>{
        document.documentElement.style.setProperty('--ev-doc-font-size',w<=390?'22px':'17px')
        await document.fonts.ready
      },width)
      const press=async b=>width<=390?b.tap():b.click()
      for(const row of expected){
        await which(row.id,row.speed)
        if(row.status==='blocked'){
          check((await panel.innerText()).includes('没有音频')&&!(await seek.count()),row)
        }else{
          check((await panel.locator('.mode').innerText()).includes(row.key),row)
          check(Number(await seek.getAttribute('max'))===row.samples,row)
          check(await panel.locator('.track>div').count()===row.blocks,row)
        }
        cases.push([width,row.key])
      }
      await which('T11',0.8)
      const jumps=panel.locator('.jumps button')
      check(await jumps.count()===5,'blocks')
      await press(jumps.nth(2))
      const read=async()=>Number(await seek.inputValue())
      check(await read()===1692000,await read())
      const layout=await panel.evaluate(el=>({
        page:document.documentElement.scrollWidth-innerWidth,
        spill:el.scrollWidth-el.clientWidth,
        buttons:Math.min(...[...el.querySelectorAll('button')].map(b=>b.getBoundingClientRect().height)),
        font:getComputedStyle(el).fontSize
      }))
      check(layout.page<=1&&layout.spill<=1&&layout.buttons>=43.9,layout)
      const name='blocks-'+width+'.png'
      await seek.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
      await p.waitForTimeout(180)
      const visible=await seek.evaluate(el=>{
        const r=el.getBoundingClientRect()
        return document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)===el
      })
      check(visible,width,'position not reachable')
      await p.screenshot({path:folder+'/'+name,animations:'disabled',timeout:30000})
      pictures.push(name)
      await press(button('开始演示'))
      await until('进行中')
      await p.waitForFunction(()=>Number(document.querySelector('.kokoro-playback .position').value)>1693200)
      await press(button('打断本轮'))
      await until('已打断')
      const first=await read()
      check(first>1693200&&first<2518800,first)
      await p.waitForTimeout(70)
      check(first===await read(),'not stopped')
      await button('开始演示').press('Enter')
      await p.waitForFunction(k=>Number(document.querySelector('.kokoro-playback .position').value)>k,first)
      await button('打断本轮').press('Enter')
      check(await read()>first,'resume')
      await press(button('回到开头'))
      check(await read()===0,'zero')
      await which('E05',1)
      await press(panel.locator('summary').filter({hasText:'用本地 WAV'}))
      const attach=panel.locator('input[type=file]')
      await attach.setInputFiles(samples.bad)
      await until('摘要不同')
      check(await button('开始演示').isVisible(),'rejected file')
      await attach.setInputFiles(samples.good)
      await panel.locator('.mode').filter({hasText:'已核对'}).waitFor()
      await press(button('播放本轮'))
      await until('进行中')
      await p.waitForFunction(()=>Number(document.querySelector('.kokoro-playback .position').value)>2400)
      await press(button('打断本轮'))
      await until('已打断')
      const audio=await read()
      check(audio>0&&audio<94800,audio)
      await speed.selectOption('1.2')
      check(await button('开始演示').isVisible()&&await read()===0,'reset')
      await seek.press('End')
      await seek.press('ArrowLeft')
      check(await read()===84599,await read())
      await press(button('开始演示'))
      await until('已到结尾')
      check(await read()===84600,await read())
      const lookup=p.locator('.wave-lookup')
      await lookup.locator('input[type=file]').setInputFiles(samples.good)
      const answer=lookup.locator('.result')
      await answer.filter({hasText:'匹配到 WAV'}).waitFor()
      check(await answer.locator('.runs>div').count()===6,'requests')
      const link=p.locator('main a[href$="speech-generation.zip"]')
      check(await link.count()===1,'archive link')
      await link.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
      const incoming=p.waitForEvent('download')
      if(width<=390) await link.tap()
      else await link.press('Enter')
      const download=await incoming
      check(download.suggestedFilename()==='speech-generation.zip','filename')
      const nameOnDisk='voice-'+width+'.zip'
      await download.saveAs(folder+'/'+nameOnDisk)
      runs.push({width,layout,first,audio,download:nameOnDisk})
    }
    return {errors,cases,runs,pictures}
  }finally{await context.close()}
}
