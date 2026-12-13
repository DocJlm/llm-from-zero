async page=>{
  const {mode,site,work,local,planned,asset} = __CONFIG__
  const widthList=[320,390,1280]
  const failures=[],visits=[],intercepted=[]
  const part='course/11-reinforcement/'
  const gradient=part+'policy-gradients-from-expectations'
  const lesson=part+'baselines-values-advantages#stop-once'
  const study=part+'evaluating-reasoning-training#episode-replay'
  const check=(value,detail)=>{if(!value) throw Error(JSON.stringify(detail))}
  page.on('pageerror',e=>failures.push(e.message))
  page.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))failures.push(m.text())})
  page.on('response',r=>{if(r.status()>=400)failures.push([r.status(),r.url()])})
  await page.context().route('https://github.com/**',async route=>{
    const url=route.request().url()
    if(mode==='pages'&&url===planned){
      intercepted.push(url)
      return route.fulfill({status:200,path:asset,contentType:'application/zip',
        headers:{'Content-Disposition':'attachment; filename="reinforcement-experiments.zip"'}})
    }
    failures.push(['unexpected GitHub request',url])
    return route.abort()
  })
  const settle=async()=>{
    await page.waitForFunction(()=>document.querySelector('#app')?.__vue_app__)
    await page.evaluate(()=>document.fonts.ready.then(()=>true))
    await page.waitForTimeout(400)
  }
  const goto=async to=>{
    const id=to.split('#')[1]
    const before=await page.evaluate(()=>performance.timeOrigin)
    await page.locator('main a[href$="'+to.split('/').pop()+'"]').first().press('Enter')
    await page.waitForURL(site+to,{timeout:60000})
    const heading=page.locator('main #'+id)
    await heading.waitFor({state:'visible',timeout:60000})
    await settle()
    const state=await heading.evaluate((h,original)=>{
      const r=h.getBoundingClientRect()
      return {title:h.innerText.replace(/\u200b/g,'').trim(),id:h.id,
        focused:h===document.activeElement,client:performance.timeOrigin===original,
        visible:r.top>=0 && r.bottom<innerHeight && h.contains(document.elementFromPoint(r.x+14,r.y+r.height/2))}
    },before)
    check(state.focused&&state.client&&state.visible,state)
    return state
  }
  const region=page.getByRole('region',{name:'采集和重放的停止规则'})
  const budget=region.getByRole('group',{name:'步数上限'}).getByRole('button')
  const rule=region.getByRole('group',{name:'采集规则'}).getByRole('button')
  const split=region.getByRole('checkbox')
  const snap=()=>region.evaluate(el=>{
    const root=document.documentElement
    const read=n=>n.innerText.replace(/\s+/g,' ').trim()
    const all=(n,sel)=>Array.from(n.querySelectorAll(sel))
    const palette=n=>{
      const source=getComputedStyle(n)
      let bg=n
      while(getComputedStyle(bg).backgroundColor==='rgba(0, 0, 0, 0)')bg=bg.parentElement
      const luminance=color=>{
        const values=color.match(/^rgb\((\d+), (\d+), (\d+)\)$/)
        if (!values)throw Error(color)
        return values.slice(1).map(n=>n/255).map(x=>x<=.04045?x/12.92:((x+.055)/1.055)**2.4)
          .reduce((t,x,i)=>t+x*[.2126,.7152,.0722][i],0)
      }
      const a=luminance(source.color),b=luminance(getComputedStyle(bg).backgroundColor)
      return (Math.max(a,b)+.05)/(Math.min(a,b)+.05)
    }
    const buttons=all(el,'button')
    const ratios=all(el,'button,.switch,.deck span,.deck b,.caption>*,.steps li>*,.verdict>*').map(palette)
    return {pressed:buttons.map(b=>b.getAttribute('aria-pressed')),input:el.querySelector('input').checked,
      deck:all(el,'.deck div').map(n=>all(n,'b,span').map(read)),
      status:all(el,'[role=status]>*').map(read),dark:root.classList.contains('dark'),
      contrast:Math.min(...ratios),colorCount:ratios.length,
      rows:all(el,'.record').map(n=>({
        labels:all(n,'.caption>*').map(read),
        cells:all(n,'li').map(li=>({text:[...li.children].map(read),next:li.matches('.next'),
          invalid:li.matches('.invalid'),end:li.matches('.ended')}))
      }))}
  })
  const measure=async()=>{
    const results=[]
    for(const size of [16,19,22]){
      const report=await region.evaluate((el,size)=>{
        const root=document.documentElement
        root.style.setProperty('--ev-doc-font-size',size+'px')
        const b=[...el.querySelectorAll('button')]
        const box=el.getBoundingClientRect()
        const clipped=[...el.querySelectorAll('button,li,li span,.caption,.deck,.verdict,.settings,.steps')]
          .filter(n=>n.scrollWidth>n.clientWidth+1||n.getBoundingClientRect().left<box.left||n.getBoundingClientRect().right>box.right)
        return {size,extent:root.scrollWidth,measured:getComputedStyle(document.querySelector('.vp-doc p')).fontSize,
          minHeight:Math.min(...b.map(n=>n.offsetHeight)),clipped:clipped.map(n=>n.innerText)}
      },size)
      results.push(report)
    }
    await page.evaluate(()=>document.documentElement.style.removeProperty('--ev-doc-font-size'))
    return results
  }
  for(const width of widthList){
    await page.setViewportSize({width,height:900})
    await page.emulateMedia({reducedMotion:'reduce',colorScheme:width===320?'dark':'light'})
    await page.goto(site+gradient,{waitUntil:'domcontentloaded',timeout:60000})
    await settle()
    const fromGradient=await goto(lesson)
    const initial=await snap()
    const shots=[]
    const shoot=async label=>{
      const file=mode+'-'+width+'-'+label+'.png'
      await region.screenshot({path:work+'/'+file})
      shots.push(file)
    }
    await shoot('initial')
    const cases=[]
    for(const separate of [false,true]){
      if(separate)await split.press('Space')
      for(let k=1;k<=3;k++){
        await budget.nth(k-1).press('Enter')
        for(let i=0;i<3;i++){
          await rule.nth(i).press('Space')
          const state=await snap()
          const sizes=await measure()
          cases.push({state,sizes})
          if(separate&&k===3&&i===0)await shoot('separate')
        }
      }
    }
    const links=page.locator('main a[href$="/reinforcement-experiments.zip"]')
    const urls=await links.evaluateAll(list=>list.map(a=>a.href))
    check(urls.length>=2&&urls.every(url=>url===(mode==='normal'?local:planned)),urls)
    const received=page.waitForEvent('download',{timeout:60000})
    await links.last().press('Enter')
    const file=await received
    check((await file.failure())===null && file.suggestedFilename()==='reinforcement-experiments.zip','download')
    const archive=mode+'-'+width+'.zip'
    await file.saveAs(work+'/'+archive)
    const toStudy=await goto(study)
    const table=await page.locator('main #episode-replay').evaluate(h=>{
      let e=h.nextElementSibling
      while(e && !e.matches('table') && !e.querySelector('table'))e=e.nextElementSibling
      const t=e.matches('table')?e:e.querySelector('table')
      return [...t.querySelectorAll('tbody tr')].map(row=>[...row.cells].map(c=>c.innerText.trim()))
    })
    const extent=await page.evaluate(()=>document.documentElement.scrollWidth)
    const back=await goto(lesson)
    const reset=await snap()
    visits.push({width,initial,cases,shots,fromGradient,toStudy,table,extent,back,reset,urls,archive})
  }
  return {failures,visits,intercepted}
}
