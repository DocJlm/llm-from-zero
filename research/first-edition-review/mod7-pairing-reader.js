async page=>{
  const {site,mode,work}=__CONFIG__
  const results=[],errors=[]
  const listen=p=>{
    p.on('pageerror',e=>errors.push(e.message))
    p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
    p.on('response',r=>{if(r.status()>=400)errors.push([r.status(),r.url()])})
  }
  listen(page)
  const ensure=(ok,why)=>{if(!ok)throw Error(JSON.stringify(why))}
  const lab=site+'labs/gpt-early'
  const jump=async(source,anchor)=>{
    await page.goto(site+source)
    await page.waitForTimeout(560)
    await page.locator('main .vp-doc a[href$="/gpt-early#'+anchor+'"]').first().press('Enter')
    await page.waitForURL(lab+'#'+anchor)
    await page.waitForTimeout(620)
    return page.evaluate(id=>{
      const h=document.getElementById(id)
      const r=h.getBoundingClientRect()
      return {id,title:h.innerText.trim(),focus:h===document.activeElement,visible:r.top>55&&r.bottom<innerHeight}
    },anchor)
  }
  const box=page.locator('main .mod7-pairs'), prior=page.locator('main .mod7')
  const shot=async (node,width,kind)=>{
    const file=mode+'-'+kind+'-'+width+'.png'
    // Capture a tall widget as one piece, outside the sticky local navigation.
    await page.setViewportSize({width,height:1850})
    await node.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
    await page.waitForTimeout(200)
    await node.screenshot({path:work+'/'+file,animations:'disabled'})
    await page.setViewportSize({width,height:960})
    return file
  }
  for(const [width,theme,source,target] of [
      [320,'dark','course/15-applications/organizing-prompts','shifted-labels'],
      [390,'light','models/gpt-early','mod7-paired'],
      [1280,'light','papers/gpt-3','mod7-paired']]){
    await page.emulateMedia({colorScheme:theme,reducedMotion:'reduce'})
    await page.setViewportSize({width,height:960})
    const arrival=await jump(source,target)
    ensure(arrival.focus&&arrival.visible,arrival)
    await box.waitFor()
    await page.evaluate(()=>document.fonts.ready.then(()=>true))
    const byName=(el,name)=>el.getByRole('button',{name,exact:true})
    await byName(prior,'复位').press('Enter')
    await prior.locator('[aria-label="演示条数"] button').nth(2).press('Enter')
    await byName(prior,'只移答案').press('Enter')
    await prior.locator('.guess button').first().press('Enter')
    const verdict=await prior.locator('.rule strong').textContent()
    ensure(verdict==='符合眼前的演示',verdict)
    const guessed=await shot(prior,width,'swap')
    await prior.locator('select').selectOption('6')
    ensure(!await prior.locator('.answers').count(),'earlier answers remained')
    await byName(prior,'直接看五次预测').press('Enter')
    const tie=await prior.locator('.deduced').innerText()
    ensure(tie.includes('这一题的答案却相同'),tie)
    await prior.locator('select').selectOption('0')
    await prior.locator('[aria-label="演示条数"] button').last().press('Enter')
    await byName(prior,'直接看五次预测').press('Enter')
    const impossible=await prior.locator('.deduced').innerText()
    ensure(impossible.includes('第 4 条'),impossible)
    const empty=await shot(prior,width,'none')
    if(width===390){
      const saving=page.waitForEvent('download')
      await page.locator('main a[href$="/mod7-pairing.zip"]').click()
      await (await saving).saveAs(work+'/'+mode+'.zip')
    }
    await byName(box,'第 13 组').press('Enter')
    await byName(box,'应该不同').press('Enter')
    const answer=await shot(box,width,'thirteen')
    await box.locator('input').press('Space')
    ensure((await box.locator('.paired-total').innerText()).includes('0 次两边都对'),'reversal')
    await byName(box,'第 5 组').press('Enter')
    ensure(!await box.locator('.solution').count()&&!await box.locator('input').isChecked(),'reset')
    await byName(box,'应该相同').press('Enter')
    ensure((await box.locator('.solution strong').first().textContent()).includes('判断正确'),'same answer')
    const rows=await box.evaluate(async el=>{
      const out=[],select=el.querySelector('select'),toggle=el.querySelector('input')
      const next=()=>new Promise(r=>requestAnimationFrame(r))
      const get=(root,s)=>[...root.querySelectorAll(s)].map(n=>n.innerText.trim())
      for(let i=0;i<45;i++){
        select.value=String(i)
        select.dispatchEvent(new Event('change',{bubbles:true}))
        await next()
        if(el.querySelector('.solution')||toggle.checked)throw Error('unreset '+i)
        el.querySelector('.guess button:last-child').click()
        await next()
        for(let order=0;order<=1;order++){
          if(order){toggle.click();await next()}
          const wire=[...el.querySelectorAll('.side')].map(node=>({
            label:node.querySelector('.map').getAttribute('aria-label'),text:node.querySelector('.mapping').innerText,
            digits:get(node,'.digits span'),path:node.querySelector('path').getAttribute('d')
          }))
          const body=[...el.querySelectorAll('tbody tr')].map(tr=>get(tr,'td, th'))
          const overflow=[el,...el.querySelectorAll('table, .side, .solution, .controls')].some(n=>n.scrollWidth>n.clientWidth+1)
          out.push([i,order,wire,body,get(el,'.arithmetic strong'),el.querySelector('.paired-total').textContent,
            el.querySelector('.challenge strong').textContent,el.querySelector('.solution strong').textContent,overflow])
        }
      }
      return out
    })
    const original=await prior.evaluate(async (el,full)=>{
      const out=[],select=el.querySelector('select')
      const counts=el.querySelectorAll('[aria-label="演示条数"] button'),modes=el.querySelectorAll('.treatments button')
      const next=()=>new Promise(r=>requestAnimationFrame(r))
      const grab=s=>[...el.querySelectorAll(s)].map(n=>n.textContent.trim())
      for (let n of (full?Array.from({length:42},(_,j)=>j):[0,1,6,41])){
        select.value=String(n)
        select.dispatchEvent(new Event('change',{bubbles:true}))
        await next()
        for (const [i,k] of [0,1,2,4].entries()){
          counts[i].click()
          await next()
          for(const m of (k<2?[0]:[0,1,2])){
            modes[m].click()
            await next()
            el.querySelector('.show').click()
            await next()
            out.push([n,k,m,grab('.pairs span'),grab('.trail span'),grab('.deduced')[0],grab('.rule b')[0],
                grab('.seeds strong'),grab('.summary')[0],el.scrollWidth-el.clientWidth])
          }
        }
      }
      return out
    },width===390)
    const size=await page.evaluate(()=>({width:innerWidth,actual:document.documentElement.scrollWidth,
      formula:document.querySelectorAll('main .katex-display').length,bad:document.querySelectorAll('main .katex-error').length,
      dark:document.documentElement.classList.contains('dark')}))
    ensure(!size.bad&&size.width===size.actual&&size.formula>0&&size.dark===(theme==='dark'),size)
    results.push({width,theme,arrival,verdict,tie,impossible,rows,original,size,screens:[guessed,empty,answer]})
  }
  return {results,errors}
}
