async page => {
  const {root,work} = __CONFIG__
  const ensure=(ok,k)=>{if(!ok)throw Error(k)}
  const errors=[],runs=[]
  page.on("response",r=>{if(r.status()>=400)errors.push(r.status()+" "+r.url())})
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text()+" "+JSON.stringify(m.location()))})
  const link=root+'course/14-evaluation-reliability/scoring-text-and-code#nested-names'
  await page.emulateMedia({reducedMotion:'reduce'})
  for (const [width,theme] of [[320,'light'],[390,'dark'],[1280,'light']]) {
    await page.emulateMedia({colorScheme:theme})
    await page.setViewportSize({width,height:960})
    await page.goto(root,{waitUntil:'domcontentloaded',timeout:90000})
    await page.waitForFunction(()=>document.querySelector('#app')?.__vue_app__)
    const icon=await page.locator('link[rel=icon][type="image/svg+xml"]').first().getAttribute('href')
    const status=await page.evaluate(async href=>{
      const file=await fetch(href)
      return [file.status,(await file.text()).includes('<svg')]
    },icon)
    ensure(icon==='/llm-from-zero/favicon.svg'&&status[0]===200&&status[1],icon+' '+status)
    await page.getByRole('button',{name:'搜索教程'}).click()
    const search=page.locator('.VPLocalSearchBox')
    await search.locator('input[type=search]').fill('标准答案少了一处，为什么还能得满分？')
    const hit=search.locator('a.result').first()
    await hit.waitFor()
    ensure(await hit.evaluate(n=>n.href)===link,await hit.evaluate(n=>n.href))
    await hit.press('Enter')
    await page.waitForURL(link)
    const heading=page.locator('main #nested-names')
    await heading.waitFor()
    await page.waitForFunction(()=>{
      const h=document.getElementById('nested-names')
      const r=h.getBoundingClientRect()
      return r.top>=0 && r.bottom<innerHeight && h.contains(document.elementFromPoint(r.left+10,r.top+r.height/2))
    })
    const panel=page.locator('main .span-sheet')
    await panel.waitFor({timeout:90000})
    await page.waitForFunction(()=>document.querySelector('#app')?.__vue_app__)
    await page.evaluate(()=>document.fonts.ready.then(()=>true))
    const extra=panel.locator('.extra'),next=panel.getByRole('button',{name:'下一种'}),prev=panel.getByRole('button',{name:'上一种'})
    await panel.evaluate(n=>n.scrollIntoView({block:'center',behavior:'instant'}))
    const states=[]
    const read=async()=>panel.evaluate(box=>{
      const docs=document.documentElement
      const get=key=>box.querySelector(key).innerText.trim()
      const steps=[...box.querySelectorAll('.line')].map(row=>({
        name:row.querySelector('.caption b').textContent,
        marks:[...row.querySelectorAll('.strip>div')].map(s=>s.querySelector('b').textContent+(s.dataset.kind||'')),
        broken:[...row.querySelectorAll('.current')].map(s=>s.querySelector('.sr').textContent.trim())
      }))
      const sizes=[]
      for (const px of [16,19,22]){
        docs.style.setProperty('--ev-doc-font-size',px+'px')
        const widths=[...box.querySelectorAll('div,button,strong,b')].filter(n=>n.clientWidth>0).map(n=>n.scrollWidth-n.clientWidth)
        sizes.push({px,width:docs.scrollWidth,over:Math.max(0,box.scrollWidth-box.clientWidth,...widths)})
      }
      docs.style.removeProperty('--ev-doc-font-size')
      return {steps,found:get('[data-found]'),missing:get('[data-missing]'),scores:[...box.querySelectorAll('.scores b')].map(b=>b.innerText),sizes}
    })
    for(const count of [2,6]){
      if(count===6)await extra.press('Enter')
      ensure(await extra.getAttribute('aria-pressed')===String(count===6),'toggle')
      for(let i=0;i<count;i++){
        const state=await read()
        ensure(state.sizes.every(s=>s.width===width && s.over<=1),JSON.stringify({width,i,count,sizes:state.sizes}))
        states.push(state)
        if ((count===2&&i===1)||(count===6&&i===2)){
          await panel.evaluate(n=>n.scrollIntoView({block:'center',behavior:'instant'}))
          await page.waitForTimeout(250)
          await panel.screenshot({path:work+'/'+width+'-'+count+'.png',animations:'disabled'})
        }
        if (i%2)await next.press('Space')
        else await next.click()
      }
      const state=await read()
      ensure(JSON.stringify(state.steps)===JSON.stringify(states.at(-count).steps),'wrap next')
      await prev.press('Enter')
      ensure(JSON.stringify((await read()).steps)===JSON.stringify(states.at(-1).steps),'wrap previous')
      await next.press('Enter')
    }
    await extra.click()
    ensure(JSON.stringify((await read()).steps)===JSON.stringify(states[0].steps),'reset')
    const questions=await page.evaluate(()=>{
      const items=[]
      for(let n=document.getElementById('nested-names').nextElementSibling;n&&!n.matches('h2,h3');n=n.nextElementSibling){
        if(n.matches('details.check-question'))items.push(n.querySelector('summary').textContent.trim())
      }
      return items
    })
    ensure(questions.length===2,'question count '+questions.length)
    for(const q of questions){
      const summary=page.locator('main summary').filter({hasText:q})
      await summary.press('Enter')
      const opened=await summary.evaluate(n=>n.parentNode.open && n.parentNode.textContent.length>100)
      ensure(opened,q)
      await summary.press('Space')
    }
    runs.push({width,theme,icon,status,hit:new URL(link).pathname+'#nested-names',questions,states})
  }
  return {runs,errors}
}
