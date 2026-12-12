async page=>{
  const {root,work,mode}=__CONFIG__
  const lab='labs/meta-step', paper='papers/maml'
  const errors=[],visits=[],cases=[]
  function watch(p) {
    p.on('pageerror',e=>errors.push(e.message))
    p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
    p.on('response',r=>{if(r.status()>=400)errors.push([r.status(),r.url()])})
  }
  watch(page)
  await page.emulateMedia({reducedMotion:'reduce'})
  const jump=async(slug,anchor)=>{
    const href=new URL(root+slug+'#'+anchor).pathname+'#'+anchor
    await page.locator('main .vp-doc a[href="'+href+'"]').first().click()
    await page.waitForURL(root+slug+'#'+anchor)
    await page.locator('main #'+anchor).waitFor()
    await page.waitForTimeout(570)
    return page.evaluate(id=>{
      const h=document.getElementById(id), r=h.getBoundingClientRect()
      return {id,visible:r.top>50&&r.bottom<innerHeight,focus:h===document.activeElement,
              overflow:document.documentElement.scrollWidth-innerWidth}
    },anchor)
  }
  async function panels(){
    const answers=page.locator('main .vp-doc h1 ~ details')
    for (const d of await answers.all()) await d.locator('summary').press('Enter')
    return page.locator('main').evaluate(el=>{
      const display=[...el.querySelectorAll('.katex-display')]
      return {answers:el.querySelectorAll('h1 ~ details[open]').length,
        bad:el.querySelectorAll('.katex-error').length, math:el.querySelectorAll('.katex').length,
        width:document.documentElement.scrollWidth-innerWidth,
        formulas:display.map(n=>[n.clientWidth,n.scrollWidth,getComputedStyle(n).overflowX])}
    })
  }
  const snapshot=async box=>box.evaluate(el=>{
    const text=selector=>Number(el.querySelector(selector).innerText)
    return {base:text('[data-base]'),loss:text('[data-loss]'),slope:text('[data-slope]'),
      rows:[...el.querySelectorAll('.quote')].map(q=>[...q.querySelectorAll('b')].map(b=>Number(b.innerText))),
      bars:[...el.querySelectorAll('.track')].map(t=>parseFloat(t.style.width)/100),
      overflow:Math.max(...[el,...el.querySelectorAll('.controls,.receipt,.quote,.line,.reason,select')].map(n=>n.scrollWidth-n.clientWidth)),
      page:document.documentElement.scrollWidth-innerWidth,
      dark:document.documentElement.classList.contains('dark'),touch:matchMedia('(pointer:coarse)').matches}
  })
  for (const width of [320,390,1280]){
    await page.setViewportSize({width,height:960})
    await page.goto(root+'course/15-applications/organizing-prompts')
    await page.waitForTimeout(800)
    const into=await jump(lab,'print-price')
    const widget=page.locator('main .meta-step')
    await widget.waitFor()
    await page.evaluate(()=>document.fonts.ready.then(()=>true))
    await widget.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
    await page.waitForTimeout(200)
    await page.screenshot({path:work+'/'+mode+'-'+width+'.png'})
    const before=await snapshot(widget)
    const options=widget.locator('select')
    for(const alpha of [0,.1,.25,.4]){
      await options.first().selectOption(String(alpha))
      for(const steps of [0,1,2,3,10]){
        await options.last().selectOption(String(steps))
        cases.push({width,alpha,steps,...await snapshot(widget)})
      }
    }
    await widget.getByRole('button',{name:'恢复初值'}).press('Enter')
    const reset=await snapshot(widget)
    if(JSON.stringify(before)!==JSON.stringify(reset))throw Error('keyboard reset '+width)
    const practice=await panels()
    if(width===390){
      const download=page.waitForEvent('download')
      await page.locator('main a[href$="/meta-step/meta-step.zip"]').first().click()
      await (await download).saveAs(work+'/'+mode+'.zip')
    }
    const origin=await jump(paper,'starting-price')
    const reading=await panels()
    const back=await jump(lab,'new-shops')
    await page.goto(root+'labs/gpt-early')
    await page.waitForTimeout(640)
    const earlier=await jump(paper,'after-example')
    visits.push({width,into,origin,back,earlier,practice,reading})
  }
  const context=await page.context().browser().newContext({isMobile:true,hasTouch:true,
    viewport:{width:360,height:960},locale:'zh-CN',deviceScaleFactor:2,colorScheme:'dark',reducedMotion:'reduce'})
  try {
    const p=await context.newPage()
    watch(p)
    await p.goto(root+lab+'#print-price')
    const box=p.locator('main .meta-step')
    await box.waitFor()
    await p.waitForTimeout(900)
    const touch=[await snapshot(box)]
    await box.locator('select').first().selectOption('0.25')
    touch.push(await snapshot(box))
    await box.getByRole('button',{name:'恢复初值'}).tap()
    touch.push(await snapshot(box))
    await box.evaluate(el=>el.scrollIntoView({behavior:'instant',block:'center'}))
    await p.screenshot({path:work+'/'+mode+'-touch.png'})
    return {cases,visits,errors,touch}
  } finally { await context.close() }
}
