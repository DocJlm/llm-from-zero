async page => {
  const {base, work, kind, cases, graph, searches, commands, sha} = __CONFIG__
  const target = base+'zh-cn/labs/graph-paths'
  const outcomes=[], errors=[]
  const check=(ok,why)=>{if(!ok)throw Error(JSON.stringify(why))}
  page.on('pageerror',e=>errors.push(e.message.slice(0,170)))
  page.on('console',m=>{
    if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text().slice(0,170))
  })
  page.on('response',r=>{if(r.status()>=400)errors.push([r.status(),r.url()])})
  await page.addInitScript(()=>{
    const writes=[]
    Object.defineProperty(window,'__labWrites',{value:writes})
    Object.defineProperty(navigator,'clipboard',{value:{writeText:async s=>writes.push(String(s))}})
  })
  const main=page.locator('main'), lab=main.locator('.path-lab')
  const fits=async()=>page.evaluate(()=>{
    const d=document.documentElement
    return d.scrollWidth<=d.clientWidth+1 && [...document.querySelectorAll('main .path-lab :is(button,.leg,.kv,.options)')]
      .every(el=>el.scrollWidth<=el.clientWidth+1 && el.getBoundingClientRect().right<=innerWidth)
  })
  const go=async url=>{
    const response=await page.goto(url,{waitUntil:'domcontentloaded'})
    check(response.ok(),url)
    await page.waitForFunction(()=>!!document.querySelector('#app')?.__vue_app__)
    await page.evaluate(()=>document.fonts.ready.then(()=>true))
  }
  const arrive=async id=>{
    await page.waitForURL(target+(id?'#'+id:''),{timeout:8500})
    await lab.waitFor({state:'attached'})
    if(id) await page.waitForFunction(anchor=>{
      const y=document.getElementById(anchor)?.getBoundingClientRect().top
      return y>20 && y<innerHeight-20
    },id,{timeout:8500})
  }
  for(const width of [320,1280]){
    await page.setViewportSize({width,height:900})
    await page.emulateMedia({colorScheme:width===320?'dark':'light',reducedMotion:'reduce'})
    const record={width,entries:[],settings:0,paths:0,ranks:[],saved:[]}
    for(const [url,hash] of [['labs/',''],['course/15-applications/fusion-and-reranking','one-hop-more'],
                                 ['course/15-applications/retrieval-grounded-answers','broken-link']]){
      await go(base+'zh-cn/'+url)
      const link=main.locator(hash?'a[href$="/labs/graph-paths#'+hash+'"]':'a[href="./graph-paths"]')
      await link.press('Enter')
      await arrive(hash)
      check(await fits(),url)
      record.entries.push(url)
    }
    await go(target)
    record.dark=await page.evaluate(()=>document.documentElement.classList.contains('dark'))
    const fav=page.getByRole('button',{name:'收藏本篇',exact:true})
    const saved=page.getByRole('button',{name:'已收藏',exact:true})
    await fav.press('Enter')
    await saved.waitFor()
    const anchor=main.locator('#one-hop-more')
    await anchor.evaluate(el=>window.scrollBy({top:el.getBoundingClientRect().top-85,behavior:'instant'}))
    await page.waitForFunction(()=>document.querySelector('.reading-progress')?.title.includes('多走一步'))
    await page.waitForTimeout(360)
    await go(base+'zh-cn/labs/')
    await go(target)
    await page.waitForFunction(()=>document.querySelector('.reading-progress')?.title.includes('多走一步'))
    record.returnTo=await anchor.evaluate(el=>Math.round(el.getBoundingClientRect().top))
    check(Math.abs(record.returnTo-85)<6,record.returnTo)
    check(await saved.getAttribute('aria-pressed')==='true','favorite')
    await saved.press('Enter')
    await fav.waitFor()
    const buttons=lab.locator('.options button')
    const toggle=async(i,v)=>{
      const box=lab.locator('input[type=checkbox]').nth(i)
      if(await box.isChecked()!==v)await box.press('Space')
      check(await box.isChecked()===v,'toggle')
    }
    for(const ref of cases){
      for(const i of [ref.join==='name'?0:1,ref.hops===2?2:3]){
        const b=buttons.nth(i)
        await b.press('Space')
        check(await b.getAttribute('aria-pressed')==='true','pressed')
      }
      await toggle(0,ref.require)
      await toggle(1,ref.missing)
      const state=await lab.evaluate(el=>({
        paths:[...el.querySelectorAll('.route[data-path]')].map(p=>({
          id:p.dataset.path,button:p.querySelector('.heading span').innerText,
          name:p.querySelector('.heading strong').innerText,why:p.querySelector('.diagnosis').innerText,
          rows:[...p.querySelectorAll('.ticket')].map(z=>z.innerText)
        })),
        answer:el.querySelector('.result strong').innerText,counts:el.querySelector('.result .quiet').innerText
      }))
      check(state.paths.length===ref.candidates.length&&state.answer===ref.answer,[ref,state])
      check(state.counts.includes('找到 '+ref.candidates.length+' 条，送审 '+ref.delivered.length+' 条'),state.counts)
      for(const [i,p] of state.paths.entries()){
        const r=ref.candidates[i], top=ref.delivered.includes(r.place)
        const label=top?(ref.delivered.length===1?'送审':'并列送审'):'未送审'
        check(p.id===r.rows.join('-')&&p.rows.join('-')===p.id&&p.name===graph.names[r.place],[p,r])
        check(p.button===label+' · '+r.score+' 分',p)
        check(p.why.includes(!r.continuous?'编号断开':!r.supported?'报名台':top?'都能对上':'没进第一名'),p)
      }
      check(await fits(),[width,ref])
      record.settings++
      record.paths+=state.paths.length
      if(!ref.require&&!ref.missing&&((ref.hops===2&&ref.join==='name')||(ref.hops===3&&ref.join==='id'))){
        const file=kind+'-'+width+'-'+ref.join+'.png'
        if(width===320)await page.setViewportSize({width,height:1450})
        await lab.evaluate(el=>window.scrollBy({top:el.getBoundingClientRect().top-132,behavior:'instant'}))
        await page.waitForTimeout(200)
        await lab.screenshot({path:work+'/'+file,animations:'disabled'})
        if(width===320)await page.setViewportSize({width,height:900})
        record.saved.push(file)
      }
    }
    await lab.getByRole('button',{name:'还原'}).click()
    check(await lab.locator('[data-path="01-04"]').count()===1,'reset')
    for(const text of ['撤下 03','资料柜和失物处','得出一样的教室']){
      const box=main.locator('details').filter({hasText:text})
      await box.locator('summary').press('Enter')
      check(await box.evaluate(el=>el.open)&&await fits(),text)
      await box.locator('summary').press('Space')
      check(!await box.evaluate(el=>el.open),text)
    }
    await main.locator('button.copy').evaluate(b=>b.click())
    check(await page.evaluate(()=>window.__labWrites.at(-1))===commands,'copy')
    const link=main.locator('a[href$="/graph-paths.zip"]')
    const [dl]=await Promise.all([page.waitForEvent('download',{timeout:8000}),link.press('Enter')])
    check(dl.suggestedFilename()==='graph-paths.zip'&&dl.url()===base+'labs/graph-paths/graph-paths.zip',dl.url())
    await dl.saveAs(work+'/'+kind+'-'+width+'.zip')
    await go(base+'zh-cn/resources/')
    for(const [file,marker] of [['labs/archive-checksums.txt','labs/graph-paths/graph-paths.zip'],
                               ['notices/experiment-packages.txt','◆ graph-paths.zip']]){
      const href=await main.locator('a[href$="/'+file+'"]').first().getAttribute('href')
      check(href.endsWith('/llm-from-zero/'+file),href)
      const response=await page.request.get(base+file)
      const content=await response.text()
      check(response.ok()&&content.includes(marker)&&content.includes(sha),file)
    }
    for(const [query,hash] of searches){
      await page.getByRole('button',{name:'搜索教程',exact:true}).click()
      const panel=page.locator('.VPLocalSearchBox')
      await panel.locator('input[type=search]').fill(query)
      const hit=panel.locator('a.result').first()
      await hit.waitFor({timeout:8000})
      const dest=await hit.evaluate(el=>decodeURIComponent(el.href))
      check(dest===target+'#'+hash,[dest,query])
      await hit.click()
      await arrive(hash)
      record.ranks.push(1)
    }
    record.spacing=[]
    const settings = page.getByRole('button',{name:'阅读设置',exact:true})
    const slider = page.locator('#reading-preferences input[type=range]').first()
    for (const px of [17,22]) {
      if(px===22){
        await settings.click()
        await slider.press('End')
        await settings.click()
      }
      await page.waitForFunction(size=>getComputedStyle(document.querySelector('.path-lab')).fontSize===size+'px',px)
      await lab.getByRole('button',{name:'还原'}).click()
      const wrap=await lab.evaluate(el=>{
        const blocks=[...el.querySelectorAll('.connection span')].map(span=>{
          const range=document.createRange()
          range.selectNodeContents(span)
          return {text:span.textContent.trim(),lines:range.getClientRects().length,
            within:span.getBoundingClientRect().right<=el.getBoundingClientRect().right+1}
        })
        const btns=[...el.querySelectorAll('button')].every(b=>b.getBoundingClientRect().right<=el.getBoundingClientRect().right+1)
        return {blocks,btns}
      })
      check(await fits() && wrap.btns && wrap.blocks.length===12 && wrap.blocks.every(b=>b.lines===1&&b.within),[width,px,wrap])
      record.spacing.push({px,unbroken:wrap.blocks.length})
      if(px===22) {
        await buttons.nth(3).press('Enter')
        check(await fits()&&await lab.locator('.route[data-path]').count()===3,'large three paths')
        await toggle(0,true)
        await toggle(1,true)
        check(await fits()&&(await lab.locator('.result strong').innerText())==='资料不足','large missing')
        await lab.getByRole('button',{name:'还原'}).click()
        if(width===320) {
          await page.setViewportSize({width,height:1740})
          const large=kind+'-320-large.png'
          await lab.evaluate(el=>window.scrollBy({top:el.getBoundingClientRect().top-136,behavior:'instant'}))
          await page.waitForTimeout(250)
          await lab.screenshot({path:work+'/'+large,animations:'disabled'})
          record.saved.push(large)
          await page.setViewportSize({width,height:900})
        }
        await settings.click()
        await page.getByRole('button',{name:'恢复默认',exact:true}).click()
        await settings.click()
      }
    }
    outcomes.push(record)
  }
  return {outcomes,errors}
}
