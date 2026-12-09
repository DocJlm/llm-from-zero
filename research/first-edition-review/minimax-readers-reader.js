async page=>{
  const {root,width,theme,out,requests,groups}=__CONFIG__
  const errors=[],shots=[],grid=[],money=[],hops=[]
  page.on('pageerror',e=>errors.push(String(e)))
  page.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  const eq=(a,b,s)=>{if(JSON.stringify(a)!==JSON.stringify(b))throw Error(page.url()+' '+s+' '+JSON.stringify([a,b]).slice(0,250))}
  const fit=async box=>{
    eq(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true,'document width')
    if(box)eq(await box.evaluate(el=>el.scrollWidth<=el.clientWidth+1),true,'widget width')
  }
  const navigate=async s=>{
    await page.locator('main a[href$="/'+s+'"]').first().click()
    await page.waitForURL(root+'/'+s)
    await page.locator('main h1').waitFor()
    await fit()
    hops.push(s)
  }
  const capture=async(box,key)=>{
    const name=key+'-'+width+'.png'
    await page.setViewportSize({width,height:1900})
    await page.evaluate(()=>document.fonts.ready.then(()=>true))
    await box.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
    await box.screenshot({path:out+'/'+name,animations:'disabled'})
    shots.push(name)
    await page.setViewportSize({width,height:900})
  }
  const size=async large=>{
    const settings=page.getByRole('button',{name:'阅读设置',exact:true})
    await settings.click()
    if(large)await page.locator('#reading-preferences input').first().press('End')
    else await page.locator('#reading-preferences').getByRole('button',{name:'恢复默认'}).click()
    await settings.click()
  }
  const extras=async n=>{
    const refs=page.locator('details.source-list')
    await refs.locator('summary').press('Enter')
    eq(await refs.locator('li').count(),n,'sources')
    const qa=page.locator('main details.check-question')
    eq(await qa.count(),6,'question count')
    for(let i=0;i<6;i++){
      await qa.nth(i).locator('summary').press('Enter')
      eq(await qa.nth(i).evaluate(el=>el.open),true,'questions')
    }
  }
  await page.setViewportSize({width,height:900})
  await page.emulateMedia({colorScheme:theme,reducedMotion:'reduce'})
  await page.goto(root+'/models/minimax-h3',{waitUntil:'load'})
  await navigate('papers/minimax-h3#frame-rule')
  const box=page.locator('.frame-grid')
  await box.waitFor()
  eq(await page.locator('html').evaluate(el=>el.classList.contains('dark')),theme==='dark','theme')
  const button=(el,name)=>el.getByRole('button',{name,exact:true})
  const slider=box.locator('input')
  const verify=async(n,chunks)=>{
    await fit(box)
    const p=requests[n-1]
    eq(await slider.inputValue(),String(n),'request')
    eq((await box.locator('.result b').innerText()).split(' ')[0],String(p.f),'output')
    eq(await box.locator('.result strong').innerText(),p.status,'status')
    eq(await box.locator('.ticks .extra').count(),p.f-n,'padding')
    eq(await box.locator('.ticks .chosen').count(),1,'chosen')
    eq(await button(box,'减少一帧').isDisabled(),n===1,'min')
    eq(await button(box,'增加一帧').isDisabled(),n===400,'max')
    eq(await box.locator('.chunks').count(),Number(chunks&&!!p.calc),'chunks shown')
    eq(await box.locator('.stop').count(),Number(chunks&&!p.calc),'refused')
    if(chunks&&p.calc)eq(await box.locator('.chunks b').allTextContents(),p.calc,'assembly')
    if(!chunks)eq(await box.locator('.compare b').innerText(),p.flipped?'顺序改变了结论。':'两种顺序在这里结论相同。','order')
    grid.push([n,chunks])
  }
  await verify(240,false)
  await capture(box,'request')
  for(const n of [107,108,192,243,244,345,346]){
    await button(box,String(n)).press('Enter')
    await verify(n,false)
  }
  await button(box,'切块与还原').click()
  await verify(346,true)
  await capture(box,'rejected')
  await button(box,'减少一帧').press('Enter')
  await verify(345,true)
  await slider.press('Home')
  await verify(1,true)
  await slider.press('End')
  await verify(400,true)
  await slider.press('ArrowLeft')
  await verify(399,true)
  for(const [i,p] of requests.entries()){
    if(!p.calc||p.f!==i+1)continue
    await slider.fill(String(i+1))
    await verify(i+1,true)
  }
  await button(box,'243').click()
  await button(box,'增加一帧').press('Enter')
  await verify(244,true)
  await size(true)
  await verify(244,true)
  await capture(box,'assembled')
  await size(false)
  await button(box,'复位').click()
  await verify(240,false)
  await extras(6)
  await navigate('labs/av-layout#full-design')
  await navigate('papers/minimax-h3#chunk-tail')
  await navigate('models/minimax-h3')
  await page.goto(root+'/models/minimax-music3',{waitUntil:'load'})
  await navigate('papers/minimax-music3#component-ledger')
  const ledger=page.locator('.storage')
  await ledger.waitFor()
  const boxes=ledger.locator('input[type=checkbox]')
  eq(await boxes.count(),5,'components')
  const check=async mask=>{
    const actual=groups[mask]
    eq(await boxes.evaluateAll(nodes=>nodes.reduce((v,el,i)=>v+(el.checked?1<<i:0),0)),mask,'mask')
    eq(await ledger.locator('.number').innerText(),actual.elements+' 个元素','total')
    eq(await ledger.locator('.caption').innerText(),actual.caption,'caption')
    eq(await ledger.locator('.line > :last-child').allTextContents(),actual.bytes,'bytes')
    await fit(ledger)
    money.push(mask)
  }
  await check(8)
  await capture(ledger,'summary')
  await button(ledger,'仅看语言模型').press('Enter')
  await check(1)
  await button(ledger,'五项全选').click()
  await check(31)
  await capture(ledger,'full')
  let prev=31
  for(let i=0;i<32;i++){
    const next=i^(i>>1)
    for(let j=0;j<5;j++)if((prev^next)&(1<<j))await boxes.nth(j).press('Space')
    await check(next)
    prev=next
  }
  await size(true)
  await button(ledger,'五项全选').click()
  await check(31)
  await capture(ledger,'full-large')
  await size(false)
  await button(ledger,'仅看主干').click()
  await check(8)
  await extras(9)
  await navigate('labs/music-hierarchy#full-design')
  await navigate('papers/minimax-music3#matrix-count')
  await navigate('models/minimax-music3#time-and-depth')
  return {width,theme,hops,errors,shots,grid,money}
}
