async page=>{
  const {base,folder,items}=__CONFIG__
  const visits=[],errors=[],exercises=[]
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
      const response=await p.goto(base+'notice',{waitUntil:'networkidle'})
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
      const summary=p.locator('main summary').filter({hasText:'提示音能查到'})
      await press(summary)
      const question=summary.locator('..')
      const layout=await question.evaluate(el=>({
        open:el.open,links:[...el.querySelectorAll('a')].map(link=>link.getAttribute('href')),
        overflow:Math.max(el.scrollWidth-el.clientWidth,document.documentElement.scrollWidth-innerWidth),
        text:el.innerText.includes('processor-results.json')&&el.innerText.includes('study-controls.zip')
      }))
      check(layout.open&&layout.overflow<=1&&layout.text,layout)
      check(items.every(row=>layout.links.includes('/llm-from-zero/'+row.note)),layout.links)
      check(layout.links.includes('#check-lab-zip'),layout.links)
      await press(question.locator('a[href="#check-lab-zip"]'))
      await p.waitForURL(base+'notice#check-lab-zip')
      exercises.push({width,...layout})
      const main=p.locator('main .archive-check')
      await press(main.getByRole('button',{name:'粘贴摘要'}))
      const saved=new Set()
      for(const row of items){
        selecting=true
        const input=main.locator('#zip-sha')
        await input.fill(row.sha.toUpperCase())
        await press(main.locator('.check'))
        const sources=main.locator('.media-sources')
        const file=sources.locator('.places a').filter({hasText:row.name})
        await file.waitFor()
        check((await file.getAttribute('href'))==='/llm-from-zero/'+row.path,row)
        const link=sources.locator('a.credit')
        check((await link.getAttribute('href'))==='/llm-from-zero/'+row.note,row)
        check((await link.getAttribute('download'))!==null,row.name)
        const zip=await sources.locator('.bundles').allInnerTexts()
        check(zip.some(t=>t.includes(row.family+'.zip'))===(row.family==='study-controls'),row.name)
        const overflow=await sources.evaluate(el=>Math.max(document.documentElement.scrollWidth-innerWidth,el.scrollWidth-el.clientWidth))
        check(overflow<=1,[width,row.name,overflow])
        selecting=false
        let name=null
        if(!saved.has(row.note)){
          const event=p.waitForEvent('download')
          await press(link)
          const item=await event
          check(item.suggestedFilename()===row.note.split('/').at(-1),item.suggestedFilename())
          name=width+'-'+item.suggestedFilename()
          await item.saveAs(folder+'/'+name)
          saved.add(row.note)
        }
        visits.push({width,font,file:row.name,credit:row.note,saved:name,overflow})
      }
    }finally{await ctx.close()}
  }
  return {visits,errors,exercises}
}
