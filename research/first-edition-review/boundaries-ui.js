async page => {
  const { base, kind, work, query, cases } = __CONFIG__
  const dest = base+'zh-cn/course/10-finetuning/chat-templates-and-labels'
  const prior = base+'zh-cn/course/15-applications/retrieval-grounded-answers'
  const results=[], errors=[]
  const check=(ok,why)=>{if(!ok)throw Error(JSON.stringify(why))}
  page.on('pageerror',e=>errors.push(e.message.slice(0,180)))
  page.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text().slice(0,180))})
  page.on('response',r=>{if(r.status()>=400)errors.push([r.status(),r.url()])})
  async function go(url){
    const resp=await page.goto(url,{waitUntil:'domcontentloaded'})
    check(resp.ok(),url)
    await page.waitForFunction(()=>!!document.querySelector('#app')?.__vue_app__)
  }
  const main=page.locator('main')
  const box=main.locator('.boundary')
  const heading=main.locator('#answer-boundary')
  const choices=box.getByRole("button")
  const layout=()=>box.evaluate(el=>{
    const doc=document.documentElement
    const x=el.getBoundingClientRect()
    const items=[...el.querySelectorAll('button,.string,.strip,.piece,.result,[role=group],.piece strong,.piece small')]
    return doc.scrollWidth<=doc.clientWidth+1 && x.right<=innerWidth+1 && x.left>=-1 &&
      items.every(item=>item.scrollWidth<=item.clientWidth+1 && item.getBoundingClientRect().right<=x.right+1)
  })
  for(const width of [320,1280]){
    await page.setViewportSize({width,height:920})
    await page.emulateMedia({colorScheme:width===320?'dark':'light',reducedMotion:'reduce'})
    await go(prior)
    await page.getByRole('button',{name:'搜索教程',exact:true}).click()
    const panel=page.locator('.VPLocalSearchBox')
    await panel.locator('input[type=search]').fill(query)
    const lead=panel.locator('a.result').first()
    await lead.waitFor({timeout:12000})
    const href=await lead.evaluate(el=>el.href)
    check(href===dest+'#answer-boundary',href)
    await lead.click()
    await page.waitForURL(href)
    await page.waitForFunction(()=>{const y=document.querySelector('main #answer-boundary')?.getBoundingClientRect().top
      return y>20&&y<innerHeight-20})
    const entry={width,rank:1,checked:[],shots:[]}
    entry.dark=await page.evaluate(()=>document.documentElement.classList.contains('dark'))
    entry.math=await main.locator('.katex').count()
    check(entry.math>0&&await main.locator('.katex-error').count()===0,'math')
    await page.getByRole('button',{name:'收藏本篇',exact:true}).press('Enter')
    const saved=page.getByRole('button',{name:'已收藏',exact:true})
    await saved.waitFor()
    await heading.evaluate(el=>window.scrollBy({top:el.getBoundingClientRect().top-85,behavior:'instant'}))
    const current=()=>page.waitForFunction(()=>document.querySelector('.reading-progress')?.title.includes('多一个空格'))
    await current()
    await page.waitForTimeout(420)
    await go(prior)
    await go(dest)
    await current()
    entry.returnTo=await heading.evaluate(el=>Math.round(el.getBoundingClientRect().top))
    check(Math.abs(entry.returnTo-85)<6&&await saved.getAttribute('aria-pressed')==='true',entry)
    await saved.press('Enter')
    const settings=page.getByRole('button',{name:'阅读设置',exact:true})
    for(const px of [17,22]){
      if(px===22) {
        await settings.click()
        await page.locator('#reading-preferences input[type=range]').first().press('End')
        await settings.click()
      }
      await page.waitForFunction(size=>getComputedStyle(document.querySelector('main .boundary')).fontSize===size+'px',px)
      const visible=t=>t.replaceAll(' ','␣').replaceAll('\n','↵')
      check(await choices.count()===cases.length,'choices')
      for (const [j,c] of cases.entries()){
        await choices.nth(j).press(j%2?'Space':'Enter')
        const state=await box.evaluate(el=>({
          selected:[...el.querySelectorAll('button')].map(b=>b.getAttribute('aria-pressed')),
          text:el.querySelector('.string').textContent,
          rows:[...el.querySelectorAll('.piece')].map(row=>[
            row.querySelector('strong').textContent,Number(row.querySelector('span').textContent),
            row.querySelector('small').textContent
          ]),
          note:el.querySelector('.result').innerText
        }))
        const wanted=c.after_naive_mask
        const pieces=c.decoded.map((s,i)=>{
          const start=c.decoded.slice(0,i).join('').length
          const label=start>=c.prefix.length?'回答':start+s.length<=c.prefix.length?'前缀':'跨界'
          return [visible(s),c.together[i],label+' · '+(i<c.before.length?'遮住':'计分')]
        })
        check(await layout()&&state.selected.every((v,n)=>v===String(n===j))
          &&state.text===visible(c.prefix+c.answer)&&JSON.stringify(state.rows)===JSON.stringify(pieces)
          &&state.note.includes(c.prefix_stable?'前缀编号相同':'前缀编号变了')
          &&state.note.includes(!wanted.length?'没有留下任何计分目标':c.prefix_stable?'完整回答':'只剩「o」'),
          {width,px,j,state,pieces})
      }
      await choices.nth(2).click()
      check(await layout(),'space switch')
      const question=main.locator('details').filter({hasText:'还有一格在计分'})
      await question.locator('summary').press('Enter')
      check(await question.evaluate(el=>el.open)&&await layout(),'open')
      await question.locator('summary').press('Space')
      check(!await question.evaluate(el=>el.open),'close')
      entry.checked.push({px,states:cases.length})
      await page.setViewportSize({width,height:1600})
      await box.evaluate(el=>window.scrollBy({top:el.getBoundingClientRect().top-128,behavior:'instant'}))
      await page.waitForTimeout(200)
      const file=kind+'-'+width+'-'+px+'.png'
      await box.screenshot({path:work+'/'+file,animations:'disabled'})
      entry.shots.push(file)
      await page.setViewportSize({width,height:920})
      if(px===22){
        await settings.click()
        await page.getByRole('button',{name:'恢复默认',exact:true}).click()
        await settings.click()
      }
    }
    results.push(entry)
  }
  return {results,errors}
}
