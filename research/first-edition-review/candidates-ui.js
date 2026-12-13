async page => {
  const { base, kind, work, query, cases } = __CONFIG__
  const dest = base+'zh-cn/course/15-applications/retrieval-vectors'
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
  const box=main.locator('.batch')
  const heading=main.locator('#candidate-batch')
  const choices=box.getByRole("button")
  const layout=()=>box.evaluate(el=>{
    const doc=document.documentElement
    const x=el.getBoundingClientRect()
    const items=[...el.querySelectorAll('button,.totals,.row,.measure,.result,[role=group],.values,.meta,.away,.question')]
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
    check(href===dest+'#candidate-batch',href)
    await lead.click()
    await page.waitForURL(href)
    await page.waitForFunction(()=>{const y=document.querySelector('main #candidate-batch')?.getBoundingClientRect().top
      return y>20&&y<innerHeight-20})
    const entry={width,rank:1,checked:[],shots:[]}
    entry.dark=await page.evaluate(()=>document.documentElement.classList.contains('dark'))
    entry.math=await main.locator('.katex').count()
    check(entry.math>0&&await main.locator('.katex-error').count()===0,'math')
    await page.getByRole('button',{name:'收藏本篇',exact:true}).press('Enter')
    const saved=page.getByRole('button',{name:'已收藏',exact:true})
    await saved.waitFor()
    await heading.evaluate(el=>window.scrollBy({top:el.getBoundingClientRect().top-85,behavior:'instant'}))
    const current=()=>page.waitForFunction(()=>document.querySelector('.reading-progress')?.title.includes('累积四次梯度'))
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
      await page.waitForFunction(size=>getComputedStyle(document.querySelector('main .batch')).fontSize===size+'px',px)
      check(await choices.count()===7,'choices')
      for(const [j,c] of cases.entries()){
        for(const idx of c.selected) {
          if(await choices.nth(idx).getAttribute('aria-pressed')==='true')continue
          await choices.nth(idx).press(j%2?'Space':'Enter')
        }
        const state=await box.evaluate(el=>({
          selected:[...el.querySelectorAll('button')].flatMap((b,i)=>b.getAttribute('aria-pressed')==='true'?[i]:[]),
          hint:el.querySelector('.quiet').textContent,
          rows:[...el.querySelectorAll('.row')].map(row=>{
            const fill=row.querySelector('.track i')
            return {id:row.querySelector('b').textContent, values:row.querySelector('.values')?
              [...row.querySelectorAll('.values span')].map(t=>t.textContent):[row.querySelector('.away').textContent],
              width:fill?fill.getBoundingClientRect().width/fill.parentElement.getBoundingClientRect().width:null}
          }),
          totals:[...el.querySelectorAll('.totals b')].map(t=>t.textContent),
          note:el.querySelector('.result').innerText
        }))
        const equal=(a,b)=>JSON.stringify(a)===JSON.stringify(b)
        check(await layout()&&equal(state.selected,c.selected)&&state.hint===c.hint&&
          state.rows.every((v,i)=>v.id===c.rows[i].id&&equal(v.values,c.rows[i].values)&&
            (v.width===null?c.rows[i].width===null:c.rows[i].width!==null&&Math.abs(v.width-c.rows[i].width)<0.0002))
          &&equal(state.totals,c.totals)&&state.note.includes(c.note),{width,px,j,state,c})
      }
      await choices.nth(5).click()
      await choices.nth(px===17?3:4).click()
      check(await layout(),'click switch')
      const question=main.locator('details').filter({hasText:'为什么 T05 的概率没变'})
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
