async page=>{
  const {base,folder,items,route,renamed}=__CONFIG__
  const visits=[],errors=[],saved=[]
  const check=(condition,item)=>{if(!condition)throw Error(JSON.stringify(item).slice(0,350))}
  for(const [width,font] of [[320,22],[1280,17]]){
    const touch=width===320
    const ctx=await page.context().browser().newContext({
      viewport:{width,height:900},hasTouch:touch,colorScheme:touch?'dark':'light',
      acceptDownloads:true,locale:'zh-CN',reducedMotion:'reduce'})
    try{
      const p=await ctx.newPage()
      p.setDefaultTimeout(12000)
      p.on('pageerror',e=>errors.push(e.message.slice(0,100)))
      p.on('response',r=>{if(r.status()>=400)errors.push(r.status())})
      p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text().slice(0,120))})
      let selecting=false
      p.on('request',r=>{
        if(/^https?:/.test(r.url())&&(!r.url().startsWith(base)||r.method()!=='GET'||selecting))errors.push(r.resourceType())
      })
      const response=await p.goto(base+route,{waitUntil:'networkidle'})
      check(response.ok(),response.status())
      await p.evaluate(async font=>{
        document.documentElement.style.setProperty('--ev-doc-font-size',font+'px')
        await document.fonts.ready
      },font)
      const press=async loc=>{
        await loc.evaluate(el=>el.scrollIntoView({behavior:'instant',block:'center'}))
        if(touch)await loc.tap()
        else await loc.press('Enter')
      }
      const main=p.locator('main .archive-check')
      const identity=main.locator('.identity')
      const guide=main.locator('.archive-notice')
      const pressMode=async text=>press(main.getByRole('button',{name:text,exact:true}))
      async function observe(row,mode){
        await main.locator('.digest span').first().filter({hasText:row.sha}).waitFor()
        check(await identity.evaluate((node,kind)=>node.classList.contains(kind),row.kind),[row,await identity.innerText()])
        const present=await guide.count()
        check(present===Number(!!row.member),[row,present])
        const overflow=await identity.evaluate(e=>Math.max(e.scrollWidth-e.clientWidth,document.documentElement.scrollWidth-innerWidth))
        check(overflow<=1,[row.name,overflow])
        selecting=false
        if(present){
          const text=await guide.innerText()
          check(text.includes(row.member)&&text.includes('THIRD_PARTY_NOTICES.md'),row)
          check(text.includes('外层 ZIP 已附')===(row.kind==='member'),row)
          const link=guide.locator('a')
          check(await link.getAttribute('href')==='/llm-from-zero/notices/THIRD_PARTY_NOTICES.txt',row)
          if(mode==='hash'){
            const event=p.waitForEvent('download')
            await press(link)
            const dl=await event
            check(dl.suggestedFilename()==='THIRD_PARTY_NOTICES.md',row)
            const file=width+'-'+row.sha.slice(0,12)+'.md'
            await dl.saveAs(folder+'/'+file)
            saved.push(file)
            if(row.member.includes('/')||row.name==='two-counter-score-v2.zip')
              await identity.screenshot({path:folder+'/'+width+'-'+row.kind+'.png',animations:'disabled'})
          }
        }
        visits.push({width,font,mode,name:row.name,kind:row.kind,visible:present,overflow})
      }
      await pressMode('粘贴摘要')
      for(const row of items){
        selecting=true
        await main.locator('#zip-sha').fill(row.sha.toUpperCase())
        await press(main.locator('.check'))
        await observe(row,'hash')
      }
      await main.locator('#zip-sha').fill('A51')
      await press(main.locator('.check'))
      check(await main.locator('.warn').count()===1&&await guide.count()===0,'short input')
      await pressMode('选择文件')
      for(const row of renamed){
        selecting=true
        await main.locator('input[type=file]').setInputFiles(folder+'/'+row.input)
        await observe(row,'file')
      }
      await pressMode('清空')
      check(!await guide.count()&&!await identity.count(),'clear')
    }finally{await ctx.close()}
  }
  return {visits,saved,errors}
}
