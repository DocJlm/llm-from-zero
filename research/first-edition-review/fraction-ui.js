async page => {
  const { base, kind, work, query, cases } = __CONFIG__
  const dest = base+'zh-cn/course/11-reinforcement/answer-verifiers'
  const prior = base+'zh-cn/course/11-reinforcement/group-relative-objectives'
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
  const box=main.locator('.fraction-rewards')
  const heading=main.locator('#fraction-rewards')
  const choices=box.getByRole("button")
  const layout=()=>box.evaluate(el=>{
    const doc=document.documentElement
    const x=el.getBoundingClientRect()
    const items=[...el.querySelectorAll('button,select,.kv,.quiet,.rules,.example,.line,.parts,.cell,.result,[role=group]')]
    return doc.scrollWidth<=doc.clientWidth+1 && x.right<=innerWidth+1 && x.left>=-1 &&
      items.every(item=>item.scrollWidth<=item.clientWidth+1 && item.getBoundingClientRect().right<=x.right+1)
  })
  for(const width of [320,1280]){
    await page.setViewportSize({width,height:920})
    await page.emulateMedia({colorScheme:width===320?'dark':'light',reducedMotion:'reduce'})
    await go(prior)
    const priorMath=await main.locator('.katex').count()
    check(priorMath>0&&await main.locator('.katex-error').count()===0,'prior math')
    await page.getByRole('button',{name:'搜索教程',exact:true}).click()
    const panel=page.locator('.VPLocalSearchBox')
    await panel.locator('input[type=search]').fill(query)
    const lead=panel.locator('a.result').first()
    await lead.waitFor({timeout:12000})
    const href=await lead.evaluate(el=>el.href)
    check(href===dest+'#fraction-rewards',href)
    await lead.click()
    await page.waitForURL(href)
    await page.waitForFunction(()=>{const y=document.querySelector('main #fraction-rewards')?.getBoundingClientRect().top
      return y>20&&y<innerHeight-20})
    const entry={width,priorMath,rank:1,checked:[],shots:[]}
    entry.dark=await page.evaluate(()=>document.documentElement.classList.contains('dark'))
    entry.math=await main.locator('.katex').count()
    check(entry.math>0&&await main.locator('.katex-error').count()===0,'math')
    await page.getByRole('button',{name:'收藏本篇',exact:true}).press('Enter')
    const saved=page.getByRole('button',{name:'已收藏',exact:true})
    await saved.waitFor()
    await heading.evaluate(el=>window.scrollBy({top:el.getBoundingClientRect().top-85,behavior:'instant'}))
    const current=()=>page.waitForFunction(()=>document.querySelector('.reading-progress')?.title.includes('两个分数'))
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
      await page.waitForFunction(size=>getComputedStyle(document.querySelector('main .fraction-rewards')).fontSize===size+'px',px)
      const pick=box.getByRole('combobox',{name:'乙的答案'})
      const lab=box.getByRole('button',{name:'Lab63 规则'})
      const parts=box.getByRole('button',{name:'三项相加'})
      const reset=box.getByRole('button',{name:'重来'})
      const labels=['标签','整段','首个数']
      await reset.press('Enter')
      check(await choices.count()===3&&await pick.inputValue()==='4/2','reset')
      const files=[]
      let count=0
      for (const item of cases) {
        await pick.selectOption(item.field)
        for (const isLab of [false,true]){
          const button=isLab?lab:parts
          await button.press(isLab?'Enter':'Space')
          const view=await box.evaluate(el=>({
            winner:el.querySelector('.result b').textContent,
            rows:[...el.querySelectorAll('.line')].map(row=>({
              answer:row.querySelector('.field').textContent,
              read:row.querySelector('.read').textContent,
              labels:[...row.querySelectorAll('.cell span')].map(x=>x.textContent),
              values:[...row.querySelectorAll('.cell b')].map(x=>Number(x.textContent.replace('−','-')))
            }))
          }))
          const scores=isLab?item.lab:item.parts
          const a=scores[0].at(-1), b=scores[1].at(-1)
          const expected=a===b?'两份同分':a>b?'甲得分高':'乙得分高'
          check(view.winner===expected&&view.rows.length===2,view)
          for(const [i,row] of view.rows.entries()){
            check(row.answer===['8/2',item.field][i]&&row.read===(isLab?row.answer:['8',item.first][i]),row)
            check(row.labels.join('/')===[...(isLab?['格式','答对']:labels),'总分'].join('/'),row)
            check(JSON.stringify(row.values)===JSON.stringify(scores[i]),{row,scores})
          }
          check(await button.getAttribute('aria-pressed')==='true' && await layout(),[width,px,item.field,isLab])
          count++
          if(item.field==='4/2'){
            await page.setViewportSize({width,height:1900})
            await box.evaluate(el=>window.scrollBy({top:el.getBoundingClientRect().top-135,behavior:'instant'}))
            await page.waitForTimeout(170)
            const file=kind+'-'+width+'-'+px+(isLab?'-lab':'-parts')+'.png'
            await box.screenshot({path:work+'/'+file,animations:'disabled'})
            files.push(file)
            await page.setViewportSize({width,height:920})
          }
        }
      }
      await reset.press('Space')
      check(await pick.inputValue()==='4/2'&&await parts.getAttribute('aria-pressed')==='true','reset to parts')
      const question=main.locator('details').filter({hasText:'把乙改成 4e1'})
      await question.locator('summary').press('Enter')
      check(await question.evaluate(el=>el.open)&&await layout(),'open')
      await question.locator('summary').press('Space')
      check(!await question.evaluate(el=>el.open),'close')
      entry.checked.push({px,states:count})
      entry.shots.push(...files)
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
