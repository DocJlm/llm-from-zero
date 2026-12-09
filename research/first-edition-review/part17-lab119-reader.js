async page=>{
  const {entry,guide,previous,width,theme,shots,work,archives,records,paths}=__CONFIG__
  const errors=[],captures=[],files=[]
  const eq=(actual,expected,name)=>{
    if(JSON.stringify(actual)!==JSON.stringify(expected))throw Error(name+' '+JSON.stringify([actual,expected]).slice(0,500))
  }
  page.on('pageerror',e=>errors.push(String(e)))
  page.on('console',m=>{if(/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  const size=height=>page.setViewportSize({width,height})
  await size(900)
  await page.emulateMedia({colorScheme:theme,reducedMotion:'reduce'})
  await page.goto(entry,{waitUntil:'load'})
  const lab=page.locator('[data-failure-mode=intervals]')
  const history=page.locator('[data-failure-mode=archive]')
  await lab.waitFor()
  await page.evaluate(()=>document.fonts.ready.then(()=>true))
  eq(await page.locator('html').evaluate(el=>el.classList.contains('dark')),theme==='dark','theme')
  const fit=async()=>{
    if(await page.evaluate(()=>document.documentElement.scrollWidth)>width)throw Error('document overflow '+page.url())
  }
  const shot=async(box,key)=>{
    const file=key+'-'+width+'.png'
    await size(1750)
    await box.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
    await box.screenshot({path:shots+'/'+file,animations:'disabled'})
    captures.push(file)
    await size(900)
  }
  const record=async box=>JSON.parse(await box.locator('.fe-record pre').textContent())
  for(const archive of archives){
    await history.locator('select').selectOption(archive.id)
    eq((await record(history)).result,archive,'archive')
    await history.locator('.fe-identities summary').click()
    eq(await history.locator('.fe-identities li').count(),archive.evidence.length,'source entries')
    await fit()
    await history.locator('.fe-identities summary').click()
  }
  eq(await history.locator('tbody td:first-of-type').allTextContents(),
      ['漏乘缩放','增量加两遍','漏乘缩放','增量加两遍'],'LoRA reference')
  await shot(history,'controls')
  const pick=lab.locator('select')
  const dec=(decision,zero)=>decision===null?'临界位置，需精度复核':
     zero?(decision?'拒绝零差异':'未拒绝零差异'):(decision?'支持所设范围内等效':'尚不支持等效')
  let observed=0,unresolved=0,minFont=100,minTickGap=100
  const saved={}
  for(const group of records){
    await pick.nth(1).selectOption(String(group.alpha))
    for(const row of group.cases){
      await pick.nth(0).selectOption(row.id)
      const pair=[row.zero_test,row.equivalence_test]
      const percents=pair.map(r=>Math.round(r.interval_level*100)+'%')
      const labels=[dec(pair[0].reject,true),dec(pair[1].reject_union_null,false)]
      if(row.near_numeric_boundary)unresolved++
      for(const digits of [4,8]){
        await pick.nth(2).selectOption(String(digits))
        const view=await lab.evaluate(el=>{
          const texts=q=>[...el.querySelectorAll(q)].map(t=>t.textContent)
          return {
            labels:texts('.fe-row-label'),chart:el.querySelector('svg title').textContent,
            record:JSON.parse(el.querySelector('.fe-record pre').textContent),
            intervals:texts('.fe-decisions p'),decisions:texts('.fe-decisions strong'),
            segments:[...el.querySelectorAll('.fe-interval')].map(line=>['x1','x2'].map(x=>Number(line.getAttribute(x)))),
            centers:[...el.querySelectorAll('circle')].map(c=>Number(c.getAttribute('cx'))),
            long:[...el.querySelectorAll('dd, .fe-decisions article, select')].filter(n=>n.scrollWidth>n.clientWidth+2).length,
            geometry:(()=>{
              const svg=el.querySelector('.fe-chart svg')
              const frame=svg.getBoundingClientRect()
              const marks=[...svg.querySelectorAll('text,line,circle,rect')].map(node=>node.getBoundingClientRect())
              const labels=[...svg.querySelectorAll('text')]
              const ticks=labels.filter(t=>t.classList.contains('fe-axis-text')).slice(1).map(t=>t.getBoundingClientRect())
              const font=Math.min(...labels.map(t=>Number.parseFloat(getComputedStyle(t).fontSize)*frame.width/620))
              const gap=Math.min(...ticks.slice(1).map((r,i)=>r.left-ticks[i].right))
              const clipped=marks.filter(r=>r.left<frame.left-0.5||r.right>frame.right+0.5||
                r.top<frame.top-0.5||r.bottom>frame.bottom+0.5).length
              const overlaps=['.fe-null','.fe-tost'].some(group=>{
                const label=svg.querySelector(group+' text').getBoundingClientRect()
                const segment=svg.querySelector(group+' .fe-interval').getBoundingClientRect()
                return label.right>=segment.left
              })
              return {width:frame.width,available:svg.parentElement.clientWidth,font,gap,clipped,overlaps}
            })(),
            scroll:document.documentElement.scrollWidth
          }
        })
        eq(view.record.result,row,'underlying values')
        eq(view.record.sources.report_sha256,group.report_sha256,'report identity')
        eq(view.record.sources.input_sha256,group.source_sha256,'input identity')
        eq(view.labels,percents,'chart levels')
        eq(view.chart,row.title+'：'+percents.join(' 与 ')+' 区间','chart title')
        eq(view.decisions,labels,'decisions')
        eq(view.intervals,pair.map((x,i)=>percents[i]+' 区间 ['+x.interval.map(v=>v.toFixed(digits)).join(', ')+']'),'endpoints')
        eq(view.long,0,'overflow in inputs/decisions')
        const g=view.geometry
        if(g.clipped||g.overlaps||g.width>g.available+1||g.gap<2||g.font<10.5)
          throw Error('graph layout '+row.id+' '+JSON.stringify(g))
        minFont=Math.min(minFont,g.font)
        minTickGap=Math.min(minTickGap,g.gap)
        if(view.scroll>width)throw Error('overflow '+row.id)
        const check=(got,value)=>{
          if(!Number.isFinite(got)||Math.abs(got-(310+400*value))>1e-9)throw Error('chart coordinate '+row.id)
        }
        eq(view.segments.length,2,'interval count')
        eq(view.centers.length,2,'center count')
        for(let i=0;i<2;i++){
          check(view.centers[i],row.estimate)
          for(let j=0;j<2;j++)check(view.segments[i][j],pair[i].interval[j])
        }
        if(digits===8&&group.alpha===0.05&&row.id==='inside')await shot(lab,'inside')
        if(digits===8&&group.alpha===0.05&&row.id==='equivalence_guard')await shot(lab,'guard')
        if(group.alpha===0.1&&row.id==='small_positive_precise'&&digits===4)await shot(lab,'level')
        if(group.alpha===0.05&&['inside','outside'].includes(row.id))
          saved[row.id+digits]={equivalence:view.intervals[1],decision:view.decisions[1]}
        observed++
      }
    }
  }
  eq(observed,66,'level rows and formats')
  eq(unresolved,2,'precision guards')
  await lab.locator('footer button').focus()
  await page.keyboard.press('Enter')
  eq(await pick.evaluateAll(items=>items.map(item=>item.value)),['wide_near_zero','0.05','4'],'reset')
  const table=history.locator('.fe-scroll')
  if(width<500){
    await table.focus()
    await page.keyboard.press('ArrowRight')
    await page.waitForFunction(()=>document.querySelector('.fe-evidence + .fe-scroll').scrollLeft>0)
    eq(await table.evaluate(el=>{
      el.scrollLeft=el.scrollWidth
      const edge=el.getBoundingClientRect()
      return [...el.querySelectorAll('tbody td:last-child')].every(td=>{
        const r=td.getBoundingClientRect()
        return r.left>=edge.left-1&&r.right<=edge.right+1
      })
    }),true,'last column of archive table')
  }
  await page.locator('a[href$="failure-evidence#rounding-reader"]').first().click()
  await page.waitForURL(guide)
  await page.locator('#rounding-reader').waitFor()
  await fit()
  for(const name of paths){
    const link=page.locator('a[href$="/'+name+'"]').first()
    const [dl]=await Promise.all([page.waitForEvent('download'),link.click()])
    eq(dl.suggestedFilename(),name,'download')
    await dl.saveAs(work+'/'+name)
    files.push(name)
  }
  await page.locator('a[href$="learning-from-failed-experiments#rounded-endpoints"]').first().click()
  await page.waitForURL(entry)
  await lab.waitFor()
  await page.goto(previous,{waitUntil:'load'})
  const edit=page.locator('.missing-condition')
  await edit.waitFor()
  await edit.getByRole('button',{name:'六题乙',exact:true}).click()
  eq(await edit.locator('.result .line b').allTextContents(),['I = 0','I = 0'],'1704 post-build regression')
  await fit()
  return {width,theme,errors,captures,files,observed,unresolved,saved,
          chart:{all_marks_inside:true,minFont,minTickGap},archive_table_checked:width<500}
}
