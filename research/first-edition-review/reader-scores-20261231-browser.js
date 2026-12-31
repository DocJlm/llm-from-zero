async page => {
  const {base,tests,expected}=__CONFIG__
  const cases=[],errors=[]
  const check=(ok,why)=>{if(!ok)throw Error(JSON.stringify(why).slice(0,380))}
  for(const width of [320,1280])for(const font of [17,22]){
    const touch=width===320
    const context=await page.context().browser().newContext({
      viewport:{width,height:900},hasTouch:touch,colorScheme:font===22?'dark':'light',reducedMotion:'reduce'})
    try{
      await context.addInitScript(n=>localStorage.setItem('llm0-reading-prefs',
        JSON.stringify({fontSize:n,lineHeight:1.85})),font)
      const p=await context.newPage()
      p.setDefaultTimeout(40000)
      p.on('pageerror',e=>errors.push(e.message.slice(0,160)))
      p.on('response',r=>{if(r.status()>=400||!r.url().startsWith(base))errors.push([r.status(),r.url().split('/').at(-1)])})
      p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text().slice(0,140))})
      const activate=async element=>{
        await element.evaluate(el=>el.scrollIntoView({behavior:'instant',block:'center'}))
        if(touch)await element.tap()
        else await element.press('Enter')
      }
      const reveal=async (summary,word)=>{
        const control=p.locator('main summary').filter({hasText:summary})
        await activate(control)
        check((await control.locator('..').innerText()).includes(word),[summary,word])
      }
      let overflow=0,trials=0
      const found=[]
      const first=await p.goto(base+'zh-cn/papers/pixtral',{waitUntil:'networkidle'})
      check(first.ok(),'landing')
      for(const [target,query] of Object.entries(tests)){
        const id=target.split('#')[1]
        const url=new URL(target,base).href
        const search=p.getByRole('button',{name:'搜索教程',exact:true})
        if(touch)await search.tap()
        else await search.press('Enter')
        const box=p.locator('.VPLocalSearchBox')
        await box.locator('input[type=search]').fill(query)
        const lead=box.locator('a.result').first()
        await p.waitForFunction(u=>document.querySelector('.VPLocalSearchBox a.result')?.href===u,url)
        if(touch)await lead.tap()
        else await lead.press('Enter')
        await p.waitForURL(url)
        await p.waitForFunction(id=>{
          const r=document.getElementById(id)?.getBoundingClientRect()
          return r&&r.top>20&&r.top<innerHeight-45
        },id)
        await p.waitForTimeout(750)
        const heading=await p.locator('main #'+id).evaluate(el=>{
          const b=el.getBoundingClientRect()
          const hit=document.elementFromPoint(b.x+10,b.y+Math.min(18,b.height/2))
          return {top:b.top,visible:el.contains(hit),size:document.documentElement.style.getPropertyValue('--ev-doc-font-size')}
        })
        check(heading.visible&&heading.size===font+'px',[width,font,id,heading])
        if(id==='window-holes')await reveal('去掉位置 9','第一条也交不出去')
        else if(id==='unused-position-rows'){
          const card=p.locator('main .position-rows')
          const switcher=card.getByRole('checkbox')
          await switcher.evaluate(el=>el.scrollIntoView({behavior:'instant',block:'center'}))
          if(touch)await switcher.tap()
          else await switcher.press('Space')
          check(await card.locator('.answer dd').innerText()==='7.75',id)
        }else if(id==='first-log-setting')await reveal('用消息的开头','先设置 WARNING 筛选命中 0 条')
        else if(id==='log-in-kernel')await reveal('为什么新输出','logging.getLogger().handlers')
        else if(id==='score-counts'){
          const card=p.locator('main .score-counts')
          await activate(card.locator('.reveal'))
          for(const [i,[n,a,b]] of expected.entries()){
            await activate(card.locator('.options button').nth(i))
            const labels=await card.locator('.exact span:first-child').allTextContents()
            check(await card.locator('input').inputValue()===String(n)&&labels.join('|')==='答对 '+a+' 题|答对 '+b+' 题',[n,labels])
            trials++
          }
          await activate(card.getByRole('button',{name:'重置',exact:true}))
          check(await card.locator('input').inputValue()==='256'&&await card.locator('.hit').count()===0,id)
        }else throw Error(id)
        overflow=Math.max(overflow,await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth))
        found.push({id,query,heading})
      }
      cases.push({width,font,found,trials,overflow})
    }finally{await context.close()}
  }
  return {cases,errors}
}
