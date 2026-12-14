async page => {
  const {base,mode,work,inputs}=__CONFIG__
  const need=(ok,data)=>{if(!ok)throw Error(JSON.stringify(data))}
  const errors=[], runs=[], rootIcon=[]
  const url=base+'zh-cn/resources/#check-lab-zip'
  let checking=false
  page.on('console',m=>{
    if(m.type()!=='error'&&!/hydration.*mismatch/i.test(m.text()))return
    const location=m.location().url
    if(location===new URL('/favicon.ico',base).href && m.text().includes('404'))rootIcon.push(404)
    else errors.push([location,m.text().slice(0,120)])
  })
  page.on('response',r=>{if(r.status()>=400)errors.push([r.status(),r.url().split('?')[0]])})
  page.on('pageerror',e=>errors.push(e.message.slice(0,180)))
  page.on('request',r=>{
    if(checking)errors.push(['request during check',r.method(),r.resourceType()])
  })
  const card=page.getByRole('region',{name:'核对下载文件'})
  const control=card.locator('input[type=file]')
  const txt=card.getByRole('textbox')
  const identity=card.locator('.identity')
  const details=card.locator('details')
  const guide=card.locator('.guide')
  const press=name=>card.getByRole('button',{name,exact:true}).press('Enter')
  const waitHash=hash=>page.waitForFunction(hash=>document.querySelector('.archive-check .digest span')?.textContent===hash,
    hash,{timeout:20000})
  const expected={small:'current',rename:'current',alter:'unknown',largest:'current',corrected:'current',old:'original',
    retired:'retired',base15:'member',base16:'member',extension:'member',bundled:'member'}
  for(const width of [320,1280]){
    await page.setViewportSize({width,height:960})
    await page.emulateMedia({colorScheme:width===320?'dark':'light',reducedMotion:'reduce'})
    await page.goto('about:blank')
    const resp=await page.goto(url,{waitUntil:'domcontentloaded',timeout:60000})
    need(resp.ok(),resp.status())
    await card.waitFor()
    await page.waitForFunction(()=>!!document.querySelector('#app')?.__vue_app__)
    await page.evaluate(()=>document.fonts.ready.then(()=>true))
    await page.waitForLoadState('networkidle')
    const visit={width,dark:await page.evaluate(()=>document.documentElement.classList.contains('dark')),checked:[],shots:[]}
    const snap=async key=>{
      const name=mode+'-'+key+'-'+width+'.png'
      await card.evaluate(e=>window.scrollBy({top:e.getBoundingClientRect().top-95,behavior:'instant'}))
      await page.screenshot({path:work+'/'+name,animations:'disabled'})
      visit.shots.push(name)
    }
    const fits=async()=>need(await card.evaluate(el=>{
      const root=document.documentElement
      return root.scrollWidth<=root.clientWidth+1 && [el,...el.querySelectorAll('input,textarea,summary,.identity,.digest span,.note,.filename,.guide')].every(n=>{
        if(!n.getClientRects().length)return true
        const r=n.getBoundingClientRect()
        return r.left>=-1 && r.right<=innerWidth+1 && n.scrollWidth<=n.clientWidth+1
      })
    }),'layout '+width)
    await snap('empty')
    const offline=mode==='stage'
    if(offline)await page.context().setOffline(true)
    checking=true
    try{
      for(const key of ['small','rename','alter','corrected','old','retired','base15','base16','extension','bundled','largest']){
        const input=inputs[key]
        await control.setInputFiles(input.path)
        await waitHash(input.hash)
        need(await identity.evaluate((el,kind)=>el.classList.contains(kind),expected[key]),key)
        const txt=await identity.innerText()
        const link=await guide.getAttribute('href')
        if(key==='rename')need(txt.includes('文件名与记录不同') && txt.includes('answer-windows.zip'),txt)
        if(key==='alter')need(txt.includes('内容与现用包不一致'),txt)
        if(key==='base15')need(link.endsWith('/delivering-a-debuggable-assistant'),link)
        if(key==='base16')need(link.endsWith('/labs/multimodal-evidence-assistant'),link)
        if(key==='bundled')need(txt.includes('也曾单独提供'),txt)
        if(key==='old')need((await card.locator('.digest span').last().textContent())===inputs.corrected.hash,key)
        await card.locator('summary').click()
        await details.locator('.note').first().waitFor()
        await fits()
        if(['base16','old','small'].includes(key))await snap(key)
        visit.checked.push([key,expected[key],link])
      }
      await press('清空')
      need(await identity.count()===0 && await control.inputValue()==='','clear')
      await press('粘贴摘要')
      await txt.fill(inputs.small.hash.slice(0,12))
      await txt.press('Enter')
      need((await card.getByRole('status').innerText()).includes('64 位'),'reject prefix')
      await txt.fill('0'.repeat(64))
      await press('核对摘要')
      await waitHash('0'.repeat(64))
      need(await guide.count()===0,'unknown digest')
      await txt.fill(' '+inputs.base15.hash.toUpperCase()+' ')
      await txt.press('Enter')
      await waitHash(inputs.base15.hash)
      await fits()
      await snap('paste')
      await press('清空')
      await press('选择文件')
      // A clear while the file is still being read must invalidate that pending result.
      await card.evaluate(el=>{
        const dt=new DataTransfer()
        const file=new File(['a'],'example.zip')
        const subtle=crypto.subtle
        const original=subtle.digest
        let release,finish
        const finished=new Promise(resolve=>{finish=resolve})
        file.arrayBuffer=()=>new Promise(resolve=>{release=resolve})
        subtle.digest=async function(...args){
          try{return await original.apply(this,args)}
          finally{delete subtle.digest;finish()}
        }
        window.releaseLookupRead=async()=>{
          release(new Uint8Array([1]).buffer)
          await finished
          await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))
          delete window.releaseLookupRead
        }
        dt.items.add(file)
        el.querySelector('.pick').dispatchEvent(new DragEvent('drop',{bubbles:true,cancelable:true,dataTransfer:dt}))
      })
      await card.locator('.hint').filter({hasText:'正在计算'}).waitFor()
      await press('清空')
      await card.locator('.hint').waitFor({state:'detached'})
      await page.evaluate(()=>window.releaseLookupRead())
      need(await identity.count()===0 && !await card.locator('.hint').count(),'stale digest')
      visit.clearedDuringRead=true
      await control.setInputFiles(inputs.small.path)
      await waitHash(inputs.small.hash)
    }finally{
      checking=false
      if(offline)await page.context().setOffline(false)
    }
    const link=await guide.evaluate(a=>a.href)
    need(link.endsWith('/zh-cn/labs/answer-windows'),link)
    await guide.click()
    await page.waitForURL(link)
    await page.locator('main h1').first().waitFor()
    visit.offline=offline
    runs.push(visit)
  }
  return {runs,rootIcon,errors}
}
