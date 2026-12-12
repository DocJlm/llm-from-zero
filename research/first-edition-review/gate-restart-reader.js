async page=>{
  const {root,work,mode}=__CONFIG__
  const errors=[],visits=[]
  const intro='course/04-neural-networks/checkpoints-and-resume',tasks='labs/index-pool'
  const training='course/12-training-systems/data-parallel-training',shared='labs/glm130b-gradient-shrink'
  const other=['labs/glm-blank-infilling','labs/chatglm-context-budget']
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  page.on('response',r=>{if(r.status()>=400)errors.push([r.status(),r.url()])})
  await page.emulateMedia({reducedMotion:'reduce'})
  const ready=async()=>{
    await page.locator('main h1').first().waitFor()
    await page.evaluate(()=>document.fonts.ready.then(()=>true))
    await page.waitForTimeout(650)
  }
  const jump=async(slug,fragment)=>{
    const url=root+slug+'#'+fragment
    const from=await page.evaluate(()=>performance.timeOrigin)
    const a=page.locator('main .vp-doc a')
    const i=await a.evaluateAll((links,href)=>links.findIndex(l=>decodeURI(l.href)===href),url)
    if(i<0)throw Error('link missing '+url)
    await a.nth(i).press('Enter')
    await page.waitForURL(u=>decodeURI(u.href)===url)
    await ready()
    return page.evaluate(({fragment,from})=>{
      const h=document.getElementById(fragment),r=h.getBoundingClientRect()
      return {fragment,top:r.top,focused:document.activeElement===h,clientRoute:performance.timeOrigin===from,
        visible:r.top>45&&r.bottom<innerHeight&&h.contains(document.elementFromPoint(r.left+12,r.top+r.height/2)),
        overflow:document.documentElement.scrollWidth-innerWidth,errors:document.querySelectorAll('main .katex-error').length}
    },{fragment,from})
  }
  const download=async key=>{
    const dl=page.waitForEvent('download')
    await page.locator('main a[href$="/'+key+'.zip"]').first().press('Enter')
    await (await dl).saveAs(work+'/'+mode+'-'+key+'.zip')
  }
  const section=async id=>page.evaluate(id=>{
    const h=document.getElementById(id),data={source:[],math:[],cells:[],blocked:[]}
    for(let el=h.nextElementSibling;el&&!el.matches('h2,h3');el=el.nextElementSibling){
      data.source.push(...[...el.querySelectorAll('pre code')].map(n=>n.textContent.trim()))
      data.math.push(...[...el.querySelectorAll('annotation')].map(n=>n.textContent.trim()))
      if(el.matches('table'))data.cells.push(...[...el.querySelectorAll('tbody tr')].map(r=>[...r.cells].map(n=>n.innerText)))
      for(const node of [el,...el.querySelectorAll('pre,.katex-display,table')]){
        if(node.scrollWidth<=node.clientWidth+2) continue
        let scroll=false
        for(let p=node;p&&!p.classList.contains('vp-doc');p=p.parentElement){
          if(['auto','scroll'].includes(getComputedStyle(p).overflowX)&&p.scrollWidth>p.clientWidth){scroll=true;break}
        }
        if(!scroll)data.blocked.push(node.tagName+' '+node.className)
      }
    }
    return data
  },id)
  for(const width of [320,390,1280]){
    const shots=[],links=[]
    const shot=async key=>{
      const name=mode+'-'+width+'-'+key+'.png'
      await page.screenshot({path:work+'/'+name,animations:'disabled'})
      shots.push(name)
    }
    await page.setViewportSize({width,height:920})
    await page.goto(root+intro)
    await ready()
    links.push(await jump(tasks,'keep-winner'))
    await shot('choice')
    if(width===390)await download('gate-restart')
    const answer=page.locator('main #keep-winner ~ details').first()
    await answer.locator('summary').press('Enter')
    const text=await answer.innerText()
    if(!text.includes('0.001802'))throw Error(text)
    const gate=await section('keep-winner')
    const panel=page.locator('main [data-index-pool]')
    const slider=panel.getByRole('slider')
    await slider.press('End')
    await slider.press('ArrowLeft')
    await slider.press('ArrowLeft')
    const result=await panel.evaluate(el=>Object.fromEntries(['visible','tail','selected'].map(k=>[k,el.querySelector('[data-value="'+k+'"]').innerText])))
    await panel.getByRole('button',{name:'恢复8个位置、均匀池'}).press('Enter')
    const reset=await slider.inputValue()
    links.push(await jump(intro,'choose-and-resume'))
    await page.goto(root+training)
    await ready()
    links.push(await jump(shared,'uneven-targets'))
    await shot('targets')
    const pair=await section('uneven-targets')
    if(width===390)await download('glm-windows')
    const choice=page.locator('main [data-walk="step"] select').nth(1)
    const options=await choice.locator('option').allInnerTexts()
    await choice.selectOption('7')
    const selected=await choice.inputValue()
    links.push(await jump(training,'three-plus-one'))
    for(const slug of other){
      await page.goto(root+slug)
      await ready()
      links.push(await jump(shared,'uneven-targets'))
    }
    visits.push({width,links,shots,gate,pair,result,reset,options,selected})
  }
  return {errors,visits}
}
