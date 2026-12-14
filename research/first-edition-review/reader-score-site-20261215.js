async page => {
  const {base,work,targets,examples}=__CONFIG__
  const first=base+'reservation-translation#score-controls'
  const second=base+'warehouse-route#two-test-sets'
  const main=page.locator('main')
  const need=(ok,reason)=>{if(!ok)throw Error(JSON.stringify(reason))}
  const errors=[],visits=[]
  page.on('pageerror',e=>errors.push(e.message.slice(0,150)))
  page.on('console',m=>{
    if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push([m.location().url,m.text().slice(0,180)])
  })
  page.on('response',r=>{if(r.status()>=400)errors.push([r.status(),r.url()])})
  async function arrive(url){
    await page.waitForURL(url,{timeout:18000})
    const id=url.split('#')[1]
    await page.waitForFunction(id=>{
      const el=document.getElementById(id)
      if(!el)return false
      const rect=el.getBoundingClientRect()
      return rect.top>=30 && rect.bottom<innerHeight
    },id,{timeout:20000})
    await page.evaluate(()=>document.fonts.ready.then(()=>true))
    const y=await page.locator('#'+id).evaluate(e=>Math.round(e.getBoundingClientRect().top))
    need(!await main.locator('.katex-error').count(),id)
    return y
  }
  for(const width of [320,1280]){
    await page.setViewportSize({width,height:920})
    await page.emulateMedia({colorScheme:width===320?'dark':'light',reducedMotion:'reduce'})
    await page.goto('about:blank')
    const r=await page.goto(first,{waitUntil:'domcontentloaded'})
    need(r.ok(),r.status())
    const row={width,positions:[await arrive(first)],shots:[],exercises:[],queries:[]}
    const settings=page.getByRole('button',{name:'阅读设置',exact:true})
    await settings.waitFor()
    row.dark=await page.evaluate(()=>document.documentElement.classList.contains('dark'))
    for(const i of [0,1]){
      const example=examples[i]
      const code=await main.locator('pre code').allTextContents()
      const lines=code.flatMap(t=>t.trim().split('\n')).filter(t=>t.startsWith('python -B '))
      need(JSON.stringify(lines)===JSON.stringify(example.commands),['commands',i,lines.length])
      need(code.filter(t=>t.trim()===example.program.trim()).length===1,['snippet',i])
      const links=await main.locator('a[href*=".zip"]').evaluateAll(as=>as.map(a=>a.href))
      const zip=links.filter(s=>s.endsWith('.zip')).map(u=>new URL(u).pathname.split('/').pop())
      need(JSON.stringify([...new Set(zip)].sort())===JSON.stringify(example.zips),[i,zip])
      const question=i?'漏交和重复交':'只改一个数字'
      const box=main.locator('details.check-question').filter({has:page.locator('summary',{hasText:question})})
      await box.locator('summary').click()
      await box.locator('p').first().waitFor()
      const answer=await box.innerText()
      need(answer.includes('7/8') && answer.includes(i?'missing_response':'6/8'),answer)
      const layout=await box.evaluate(el=>{
        const first=el.getBoundingClientRect()
        window.scrollBy({top:first.top-125,behavior:'instant'})
        const rect=el.getBoundingClientRect()
        return {excess:document.documentElement.scrollWidth-document.documentElement.clientWidth,
          paragraphs:[...el.querySelectorAll('p')].map(p=>p.scrollWidth-p.clientWidth),
          left:rect.left,right:rect.right}
      })
      need(layout.excess<=1 && layout.paragraphs.every(n=>n<=1) && layout.left>=0 && layout.right<=width,layout)
      const shot='scores-'+width+'-'+i+'.png'
      await page.screenshot({path:work+'/'+shot,animations:'disabled'})
      row.shots.push(shot)
      row.exercises.push({commands:lines.length,layout,zip})
      const url=i?first:second
      const link=box.locator('a').filter({hasText:i?'预约通知':'仓库路线'})
      need(await link.evaluate(a=>a.href)===url,url)
      await link.click()
      row.positions.push(await arrive(url))
    }
    for(const i of [1,0,2,3,4,5]){
      const target=targets[i]
      const expected=new URL(target.top[0],base).href
      await page.getByRole('button',{name:'搜索教程',exact:true}).click()
      const popup=page.locator('.VPLocalSearchBox')
      await popup.locator('input[type=search]').fill(target.query)
      await page.waitForFunction(u=>document.querySelector('.VPLocalSearchBox a.result')?.href===u,expected,{timeout:20000})
      await popup.locator('a.result').first().click()
      row.queries.push([i,await arrive(expected)])
    }
    visits.push(row)
  }
  return {visits,errors}
}
