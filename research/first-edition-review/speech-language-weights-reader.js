async page => {
  const {root,width,theme,out}=__CONFIG__
  const errors=[],views=[],captures=[]
  const eq=(a,b,s)=>{if(JSON.stringify(a)!==JSON.stringify(b))throw Error(s+' '+JSON.stringify([a,b]).slice(0,300))}
  page.on('pageerror',e=>errors.push(String(e)))
  page.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  await page.setViewportSize({width,height:900})
  await page.emulateMedia({colorScheme:theme,reducedMotion:'reduce'})
  const fit=async()=>{
    eq(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true,'document width')
  }
  const follow=async s=>{
    await fit()
    await page.locator('main a[href$="/'+s+'"]').first().click()
    await page.waitForURL(root+'/'+s)
    await page.locator('main h1').waitFor()
    await fit()
  }
  await page.goto(root+'/models/minimax-speech',{waitUntil:'load'})
  await follow('papers/minimax-speech#weights')
  const box=page.locator('.speech-weights')
  await box.waitFor()
  await page.evaluate(()=>document.fonts.ready.then(()=>true))
  eq(await page.locator('html').evaluate(el=>el.classList.contains('dark')),theme==='dark','theme')
  // Check opaque computed colors for the numbers, selected mode and reset action.
  // https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html
  const contrasts=[]
  const contrast=async()=>{
    const rows=await box.evaluate(el=>{
      const rgb=s=>s.match(/[\d.]+/g).map(Number)
      const luminance=arr=>{
        const [r,g,b]=arr.map(v=>v/255).map(x=>x<=0.04045?x/12.92:((x+0.055)/1.055)**2.4)
        return 0.2126*r+0.7152*g+0.0722*b
      }
      const targets=['.reset','.counts > :nth-child(7)','.counts > :nth-child(8)',
        '.weights [aria-pressed="true"]','.score:first-child strong','.score:nth-child(2) strong']
      return targets.map(target=>{
        const text=el.querySelector(target)
        const fg=rgb(getComputedStyle(text).color)
        let bg
        for(let p=text;p;p=p.parentElement){
          const color=rgb(getComputedStyle(p).backgroundColor)
          if(color.length===3||color[3]===1){bg=color;break}
          if(color[3]!==0)throw Error('translucent background')
        }
        if(!bg||fg.length!==3)throw Error('unknown background or foreground')
        const [a,b]=[luminance(fg),luminance(bg)].sort((a,b)=>b-a)
        return {target,fg,bg,ratio:(a+0.05)/(b+0.05)}
      })
    })
    for(const r of rows)if(r.ratio<4.5)throw Error('contrast '+JSON.stringify(r))
    contrasts.push(rows)
  }
  const capture=async key=>{
    const name=key+'-'+width+'.png'
    await page.setViewportSize({width,height:1500})
    await box.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
    await box.screenshot({path:out+'/'+name,animations:'disabled'})
    await page.setViewportSize({width,height:900})
    await contrast()
    captures.push(name)
  }
  const check=async (n,words)=>{
    await fit()
    eq(await box.evaluate(el=>el.scrollWidth<=el.clientWidth+1),true,'widget width')
    eq(await box.locator('select').inputValue(),String(n),'number of copies')
    const avg=words?[600/(200+10*n),(200+200*n)/(200+10*n)]:[2,22/3]
    eq(await box.locator('.score strong').allTextContents(),avg.map(x=>x.toFixed(2)+'%'),'percent')
    const verdict=words?['B 较低','两者相同','A 较低','A 较低','A 较低'][n-1]:'A 较低'
    eq(await box.locator('.scores > .head b').innerText(),verdict,'order')
    eq(await box.locator('.weights [aria-pressed="true"]').innerText(),words?'每个词等权':'每种语言等权','selection')
    eq((await box.locator('.counts > *').allTextContents()).slice(4),
       ['甲','100','3','1','乙','100','3','1','丙',String(n*10),'0',String(n*2)],'counts')
    views.push([n,words,verdict])
  }
  for(let n=1;n<=5;n++){
    await box.locator('select').selectOption(String(n))
    for(const [i,key] of ['每种语言等权','每个词等权'].entries()){
      await box.getByRole('button',{name:key}).press('Enter')
      await check(n,i===1)
      if(n===1)await capture(i===0?'equal':'pooled')
    }
  }
  await box.getByRole('button',{name:'复位'}).click()
  await check(1,false)
  const settings=page.getByRole('button',{name:'阅读设置',exact:true})
  await settings.click()
  await page.locator('#reading-preferences input').first().press('End')
  await settings.click()
  await box.locator('select').selectOption('2')
  await box.getByRole('button',{name:'每个词等权'}).click()
  await check(2,true)
  await capture('large')
  await settings.click()
  await page.locator('#reading-preferences').getByRole('button',{name:'恢复默认'}).click()
  await settings.click()
  const details=page.locator('main details.check-question')
  eq(await details.count(),6,'questions')
  for(let i=0;i<6;i++){
    const d=details.nth(i)
    await d.locator('summary').press('Enter')
    eq(await d.evaluate(el=>el.open),true,'details')
  }
  const refs=page.locator('details.source-list')
  await refs.locator('summary').press('Enter')
  eq(await refs.locator('li').count(),2,'sources')
  await follow('labs/reference-voice#full-design')
  await follow('papers/minimax-speech#table-two')
  await follow('models/minimax-speech#reference-modes')
  return {width,theme,errors,views,captures,contrasts}
}
