async page=>{
  const {base,items}=__CONFIG__
  const errors=[],checks=[],observed=[]
  const need=(ok,context)=>{if(!ok)throw Error(JSON.stringify(context).slice(0,600))}
  for (const width of [320,1280]) {
    const c=await page.context().browser().newContext({viewport:{width,height:915},hasTouch:width===320,reducedMotion:'reduce',locale:'zh-CN'})
    try {
      const p=await c.newPage()
      p.setDefaultTimeout(15000)
      p.on('pageerror',e=>errors.push(e.message.slice(0,140)))
      p.on('response',r=>{if(r.status()>=400)errors.push(r.status())})
      p.on('request',r=>{if(/^https?:/.test(r.url())&&!r.url().startsWith(base)) errors.push('external')})
      p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text())) errors.push(m.text().slice(0,160))})
      const press=async el=>width===320?el.tap():el.press('Enter')
      const go=async path=>{
        const result=await p.goto(base+'zh-cn/'+path,{waitUntil:'networkidle'})
        need(result.ok(),path)
      }
      for(const [path,tag,query] of items){
        const story=base+'zh-cn/course/'+path
        const expected=story+'#'+tag
        await go('course/'+path)
        await press(p.getByRole('button',{name:'收藏本篇',exact:true}))
        const saved=p.getByRole('button',{name:'已收藏',exact:true})
        await saved.waitFor()
        need(await saved.getAttribute('aria-pressed')==='true',tag)
        await go('papers/pixtral')
        await p.getByRole('button',{name:'搜索教程',exact:true}).click()
        const box=p.locator('.VPLocalSearchBox')
        await box.locator('input[type=search]').fill(query)
        const first=box.locator('a.result').first()
        await first.waitFor()
        await p.waitForFunction(url=>document.querySelector('.VPLocalSearchBox a.result')?.href===url,expected)
        need(await first.evaluate(a=>a.href)===expected,[tag,'wrong lead'])
        await first.click()
        await p.waitForURL(expected)
        const anchor=p.locator('main #'+tag)
        await anchor.waitFor()
        await p.waitForFunction(key=>{
          const y=document.getElementById(key)?.getBoundingClientRect().top
          return y>40 && y<innerHeight-70
        },tag)
        await p.waitForTimeout(3300)
        const y=await anchor.evaluate(el=>el.getBoundingClientRect().top)
        const progress=p.locator('.reading-progress').first()
        const title=await progress.getAttribute('title')
        const heading=(await anchor.innerText()).replaceAll('\u200b','').trim()
        need(y>=95 && y<170 && heading.includes(query),[tag,width,y,heading])
        await go('reading')
        const link=p.locator('main [aria-labelledby=recent-reading] a[href$="/'+path.split('/').at(-1)+'"]')
        await link.waitFor()
        const label=await link.locator('..').locator('small').innerText()
        const item=p.locator('main .saved-item')
        need(await item.count()===1 && await item.locator('a').evaluate(a=>a.href)===story,[width,tag,'saved route'])
        await link.click()
        await p.waitForURL(story)
        await saved.waitFor()
        await p.waitForTimeout(3300)
        const restored=await anchor.evaluate(e=>e.getBoundingClientRect().top)
        observed.push({width,query,tag,heading,title,label,y,restored})
        await go('reading')
        await press(item.locator('button'))
        await p.getByText('已移除收藏。',{exact:true}).waitFor()
        await p.reload({waitUntil:'networkidle'})
        need(await item.count()===0 && await link.count()===1,[width,tag,'bookmark removal'])
        checks.push({width,tag,link:true,removed:true,history:true,offset:Math.abs(y-restored),
          named:title.includes(query)&&label.includes(query)})
      }
    }finally{await c.close()}
  }
  return {errors,checks,observed}
}
