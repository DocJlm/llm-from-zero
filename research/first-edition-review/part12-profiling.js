async page=>{
  const {root,width,theme,work,out,sessions,listing,prior}=__CONFIG__
  const errors=[],states=[],shots=[]
  const check=(ok,why)=>{if(!ok)throw Error(why+' '+page.url())}
  page.on('pageerror',e=>errors.push(String(e)))
  page.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  await page.setViewportSize({width,height:870})
  await page.emulateMedia({colorScheme:theme,reducedMotion:'reduce'})
  const course=root+'/course/12-training-systems/'
  const plan=course+'training-plan-and-recovery'
  const chapter=course+'training-profiling'
  const main=page.locator('main')
  const lab=main.locator('.training-rates')
  const radio=key=>lab.getByRole('radio',{name:key==='reference'?'首次计时':'读者包复跑',exact:true})
  await page.goto(plan)
  await main.locator('a[href*="training-profiling#updates-and-targets"]').first().click()
  await page.waitForURL(chapter+'#updates-and-targets')
  await lab.waitFor()
  await page.evaluate(()=>document.fonts.ready.then(()=>true))
  const inspect=async (session,font,expanded)=>{
    const expected=sessions[session]
    const state=await lab.evaluate(el=>{
      const list=s=>[...el.querySelectorAll(s)]
      const values=s=>list(s).map(v=>v.textContent.trim())
      return {font:getComputedStyle(el).fontSize,inner:el.clientWidth,
        dark:document.documentElement.classList.contains('dark'),
        doc:[document.documentElement.scrollWidth,innerWidth],wide:[el,...list('label,div,span,strong,summary')].filter(n=>n.clientWidth&&n.scrollWidth>n.clientWidth+1).map(n=>[n.tagName,n.className,n.clientWidth,n.scrollWidth]),
        overflow:document.documentElement.scrollWidth>innerWidth+1||[el,...list('label,div,span,strong,summary')].some(
          n=>n.clientWidth&&n.scrollWidth>n.clientWidth+1),
        selected:list('input:checked').map(n=>n.value),active:values('.chosen'),
        controls:list('label').map(n=>n.getBoundingClientRect().height),
        counts:values('.reading span'),ms:values('.reading strong'),
        labels:values('.axis strong'),limits:values('.axis span'),
        rates:values('.measure span'),fractions:list('.fill').map(n=>n.getBoundingClientRect().width/n.parentElement.getBoundingClientRect().width),
        status:el.querySelector('[role=status]').textContent.replace(/\s/g,''),
        raw:list('.samples span').map(n=>n.innerText.trim()),open:el.querySelector('details').open}
    })
    const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b)
    const name=session==='reference'?'首次计时':'读者包复跑'
    const need=(ok,why)=>check(ok,why+' '+JSON.stringify(state))
    const rows=[expected.rows.T4,expected.rows.T8]
    need(state.dark===(theme==='dark')&&state.font===font+'px'&&!state.overflow,'layout')
    need(state.controls.length===2&&state.controls.every(h=>h>=43.9),'control height')
    need(same(state.selected,[session])&&same(state.active,[name]),'selection')
    need(same(state.counts,rows.map(r=>'10 次更新 · '+r.valid_targets+' 个目标')),'targets')
    need(same(state.ms,rows.map(r=>(r.total_ns/1e6).toFixed(4)+' ms')),'time')
    need(same(state.labels,['每秒更新次数','每秒有效目标数'])&&same(state.limits,['0 至 800 次','0 至 12000 个']),'axes')
    const rates=[...rows.map(r=>r.updates_per_second),...rows.map(r=>r.combined_targets_per_second)]
    need(same(state.rates,rates.map(n=>n.toFixed(2))),'rates')
    need(state.fractions.length===4&&state.fractions.every((v,i)=>Math.abs(v-rates[i]/[800,800,12000,12000][i])<.001),'bar geometry')
    need(state.status.includes(name)&&state.status.includes(expected.updates_ratio.toFixed(3))&&state.status.includes(expected.targets_ratio.toFixed(3)),'live text')
    need(state.open===expanded,'open')
    if(expanded)need(same(state.raw,rows.flatMap(r=>r.samples_ns.map(v=>(v/1e6).toFixed(4)))),'sample order')
    const {raw,...record}=state
    states.push(record)
  }
  const snap=async tag=>{
    const name=tag+'-'+width+'.png'
    await page.setViewportSize({width,height:1850})
    await lab.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
    await lab.screenshot({path:out+'/'+name,animations:'disabled'})
    shots.push(name)
    await page.setViewportSize({width,height:870})
  }
  await inspect('reference',17,false)
  await snap('initial')
  await radio('reference').press('ArrowRight')
  await inspect('replay',17,false)
  await lab.locator('summary').press('Enter')
  await inspect('replay',17,true)
  await snap('replay')
  await radio('replay').press('ArrowLeft')
  await inspect('reference',17,true)
  const settings=page.getByRole('button',{name:'阅读设置',exact:true})
  for(const size of [16,18,19,20,21,22]){
    await settings.click()
    const slider=page.locator('#reading-preferences input').first()
    await slider.press(size===16?'Home':'ArrowRight')
    if(size===18)await slider.press('ArrowRight')
    await page.keyboard.press('Escape')
    await inspect('reference',size,true)
    await radio('replay').check()
    await inspect('replay',size,true)
    if(size===22)await snap('largest')
    await radio('reference').check()
  }
  await settings.click()
  await page.locator('#reading-preferences').getByRole('button',{name:'恢复默认'}).click()
  await page.keyboard.press('Escape')
  await lab.locator('summary').press('Space')
  await inspect('reference',17,false)
  const quiz=main.locator('.check-question').filter({hasText:'5,413.48'})
  await quiz.locator('summary').press('Enter')
  check((await quiz.innerText()).includes('5,138.65'),'explanation')
  const code=main.locator('.language-python pre code')
  check(await code.count()===3&&((await code.last().innerText()).trim()===listing.trim()),'rendered snippet')
  const sources=page.locator('details.source-list')
  await sources.locator('summary').click()
  const links=await sources.locator('a').evaluateAll(nodes=>nodes.map(n=>n.href))
  check(links.length===5&&links.filter(s=>s.includes('/blob/'+prior+'/')).length===2,'article sources')
  const command=page.locator('.related-reading a[href$="/67-training-profiling/run_lab.py"]')
  check(await command.count()===1,'source code')
  const download=page.waitForEvent('download',{timeout:20000})
  await main.getByRole('link',{name:'第十二编训练系统实验包',exact:true}).click()
  const zip=await download
  await zip.saveAs(work+'/training-systems.zip')
  await page.goto(chapter+'#token-s的分母-也需要写清楚')
  await main.locator('#token-s的分母-也需要写清楚').waitFor()
  await main.locator('a[href="#updates-and-targets"]').filter({hasText:'两次运行的对照图'}).first().click()
  await page.waitForURL(chapter+'#updates-and-targets')
  await main.getByRole('link',{name:'第 1215 节',exact:true}).first().click()
  await page.waitForURL(plan)
  const slugs=['labs/index-pool','labs/mhc-mixing','labs/sao-credit','course/12-training-systems/training-precision','course/12-training-systems/training-profiling']
  const diagrams=[]
  for(const slug of slugs){
    await page.goto(root+'/'+slug)
    await page.evaluate(()=>document.fonts.ready.then(()=>true))
    const row=await page.evaluate(()=>{
      const samples=[...document.querySelectorAll('.vp-doc pre:not([class])')]
      function collect(){
        const blocks=samples.map(pre=>{
          pre.scrollLeft=pre.scrollWidth
          const info={visible:pre.clientWidth,full:pre.scrollWidth,offset:pre.scrollLeft,overflow:getComputedStyle(pre).overflowX}
          pre.scrollLeft=0
          return info
        })
        return {doc:document.documentElement.scrollWidth,blocks}
      }
      const production=collect()
      for(const pre of samples)pre.style.overflowX='visible'
      const withoutScroll=collect()
      for(const pre of samples)pre.style.removeProperty('overflow-x')
      return {production,withoutScroll,restored:collect()}
    })
    const {production,withoutScroll,restored}=row
    check(production.doc<=width+1&&JSON.stringify(production)===JSON.stringify(restored),'page width '+JSON.stringify(row))
    check(production.blocks.length>0&&production.blocks.every(b=>b.visible>0&&b.overflow==='auto'&&Math.abs(b.full-b.visible-b.offset)<=1),'scroll end')
    if(width===320)check(withoutScroll.doc>width,'missing reproduction')
    diagrams.push({slug,production,withoutScroll})
  }
  check(diagrams.flatMap(d=>d.production.blocks).length===9,'all plain diagrams')
  return {width,theme,states,diagrams,shots,links,errors,download:zip.suggestedFilename(),browser:await page.evaluate(()=>navigator.userAgent)}
}
