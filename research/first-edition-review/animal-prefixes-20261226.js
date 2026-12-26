async page=>{
  const cfg=__CONFIG__, base=cfg.base
  const check=(ok,ctx)=>{ if(!ok)throw Error(JSON.stringify(ctx)) }
  const visits=[],errors=[],icons=[]
  page.on('pageerror',e=>errors.push(e.message.slice(0,140)))
  page.on('response',r=>{
    if(r.status()<400)return
    if(r.url()===new URL('/favicon.ico',base).href&&r.status()===404)icons.push(404)
    else errors.push([r.status(),r.url().split('?')[0]])
  })
  page.on('console',msg=>{
    if(msg.type()!=='error'&&!/hydration.*mismatch/i.test(msg.text()))return
    if(msg.location().url!==new URL('/favicon.ico',base).href)errors.push(msg.text().slice(0,120))
  })
  const main=page.locator('main')
  const settings=page.getByRole('button',{name:'阅读设置',exact:true})
  const panel=main.locator('.animal-lab')
  const labels=panel.locator('.choices label')
  const radios=panel.getByRole('radio')
  const sliders=panel.getByRole('slider')
  const reset=panel.getByRole('button',{name:'各给一半'})
  const extreme=panel.locator('.presets button').last()
  async function open(target,query){
    await page.goto('about:blank')
    const r=await page.goto(base+'zh-cn/resources/',{waitUntil:'domcontentloaded'})
    check(r.ok(),r.status())
    await settings.waitFor()
    await page.getByRole('button',{name:'搜索教程',exact:true}).click()
    const search=page.locator('.VPLocalSearchBox')
    await search.locator('input[type=search]').fill(query)
    const url=new URL(target,base).href
    await page.waitForFunction(u=>document.querySelector('.VPLocalSearchBox a.result')?.href===u,url,{timeout:25000})
    await search.locator('a.result').first().click()
    await page.waitForURL(url,{timeout:20000})
    await page.waitForFunction(id=>{
      const h=document.getElementById(id)
      if(!h)return false
      const t=h.getBoundingClientRect().top
      return t>=15&&t<innerHeight-25
    },target.split('#').at(-1),{timeout:20000})
    await page.evaluate(()=>document.fonts.ready.then(()=>true))
    check(await main.locator('.katex-error').count()===0,'math rendering')
  }
  async function typeSize(size){
    if(size===22){
      await settings.click()
      await page.getByRole('slider',{name:/字号/}).press('End')
      await settings.click()
    }
    await page.waitForFunction(n=>getComputedStyle(document.querySelector('.vp-doc p')).fontSize===n+'px',size)
  }
  async function defaultSize(){
    await settings.click()
    await page.getByRole('button',{name:'恢复默认',exact:true}).click()
    await page.keyboard.press('Escape')
  }
  async function status(mode,values,correct,mean,loss){
    const state=await panel.evaluate(el=>{
      const all=s=>Array.from(el.querySelectorAll(s))
      const ids=all('.sample').map(r=>Array.from(r.querySelectorAll('.ids span'),n=>Number(n.textContent)))
      return {ids,clues:all('.clue').length,unknowns:all('.unknown').length,
         mode:all('input[type=radio]').findIndex(n=>n.checked),
         values:all('input[type=range]').map(n=>n.valueAsNumber),
         metrics:all('.metrics strong').map(n=>n.textContent),
         chance:el.querySelector('.chance').innerText,words:all('.sample strong').map(n=>n.textContent)}
    })
    const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b)
    check(state.mode===mode&&eq(state.values,values),state)
    check(eq(state.ids,cfg.rows[mode].map(r=>r.ids))&&eq(state.words,cfg.rows[mode].map(r=>r.word)),state)
    check(state.unknowns===2&&state.clues===(mode===2?6:0),state)
    check(eq(state.metrics,[mean+'%',loss])&&eq(state.chance.match(/\d+%/g),correct.map(p=>p+'%')),state)
    return state.metrics
  }
  async function measure(el){
    const result=await el.evaluate(e=>{
      const view=document.documentElement.clientWidth
      const values=[e,...e.querySelectorAll('input[type=range],label,button,.ids,.metrics,.result,.sample')].map(c=>{
        const box=c.getBoundingClientRect()
        return Math.max(c.scrollWidth-c.clientWidth,box.right-view,-box.left)
      })
      return {page:document.documentElement.scrollWidth-view,max:Math.ceil(Math.max(...values)),height:Math.ceil(e.getBoundingClientRect().height)}
    })
    check(result.max<=1&&result.page<=1,result)
    return result
  }
  for(const width of [320,1440]){
    await page.setViewportSize({width,height:960})
    await page.emulateMedia({colorScheme:width===320?'dark':'light',reducedMotion:'reduce'})
    const record={width,environment:[],quiz:[]}
    await open(cfg.first,cfg.firstQuery)
    const env=main.locator('details').filter({has:page.locator('summary',{hasText:'固定版本多了五个'})})
    check(await env.count()===1,'one dependency question')
    for(const size of [17,22]){
      await typeSize(size)
      await env.locator('summary').press('Enter')
      const text=await env.innerText()
      check(['Pillow','iniconfig','pluggy','82 + 2 + 3 = 87'].every(s=>text.includes(s)),text)
      record.environment.push({size,...await measure(env)})
      await env.locator('summary').press('Enter')
    }
    await defaultSize()
    await open(cfg.second,cfg.secondQuery)
    await panel.waitFor()
    const dark=await page.evaluate(()=>document.documentElement.classList.contains('dark'))
    check(dark===(width===320),dark)
    record.dark=dark
    for(const size of [17,22]){
      await typeSize(size)
      const states=[]
      states.push(await status(0,[50],[50,50],50,'0.693'))
      await sliders.first().press('End')
      states.push(await status(0,[100],[100,0],50,'正无穷'))
      await sliders.first().press('Home')
      states.push(await status(0,[0],[0,100],50,'正无穷'))
      await reset.click()
      for(let n=0;n<3;n++)await sliders.first().press('PageUp')
      states.push(await status(0,[80],[80,20],50,'0.916'))
      const layoutA=await measure(panel)
      await radios.first().press('ArrowRight')
      states.push(await status(1,[50],[50,50],50,'0.693'))
      await extreme.click()
      states.push(await status(1,[100],[100,0],50,'正无穷'))
      await labels.nth(2).click()
      states.push(await status(2,[50,50],[50,50],50,'0.693'))
      check(await sliders.count()===2,'two sliders')
      await sliders.first().press('End')
      states.push(await status(2,[100,50],[100,50],75,'0.347'))
      await sliders.nth(1).press('Home')
      states.push(await status(2,[100,0],[100,100],100,'0.000'))
      await reset.press('Enter')
      await extreme.press('Enter')
      states.push(await status(2,[100,0],[100,100],100,'0.000'))
      const layoutB=await measure(panel)
      const shot='prefix-'+width+'-'+size+'.png'
      const height=Math.max(960,layoutB.height+280)
      if(height>960)await page.setViewportSize({width,height})
      await panel.evaluate(e=>e.scrollIntoView({block:'center',behavior:'instant'}))
      await panel.screenshot({path:cfg.out+'/'+shot,animations:'disabled'})
      if(height>960)await page.setViewportSize({width,height:960})
      await radios.nth(2).press('ArrowRight')
      states.push(await status(0,[50],[50,50],50,'0.693'))
      for(const [term,expected] of [['平均答对概率不变','0.693'],['偷看','371']]){
        const answer=main.locator('details').filter({has:page.locator('summary',{hasText:term})})
        check(await answer.count()===1,term)
        await answer.locator('summary').press('Enter')
        check((await answer.innerText()).includes(expected),term)
        if(expected==='0.693')check(await answer.locator('.katex').count()>=3,'formula')
        await answer.locator('summary').press('Enter')
      }
      record.quiz.push({size,states,layoutA,layoutB,shot,captureHeight:height})
    }
    await defaultSize()
    visits.push(record)
  }
  return {visits,errors,icons}
}
