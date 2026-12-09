async page=>{
  const {url,width,theme,out,work,paths,code}=__CONFIG__
  const errors=[],states=[],shots=[],layouts=[]
  const need=(ok,msg)=>{if(!ok)throw Error(width+' '+msg)}
  const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b)
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  await page.setViewportSize({width,height:900})
  await page.emulateMedia({colorScheme:theme,reducedMotion:'reduce'})
  await page.goto(url)
  const main=page.locator('main')
  const lab=main.locator('.resume-cursor')
  const clear=lab.getByRole('checkbox',{name:'清空动量'}),skip=lab.getByRole('checkbox',{name:'从预取末尾读'})
  const q=main.locator('.check-question').filter({hasText:'为什么两种错误一起出现'})
  const shot=async (target,key)=>{
    const file=key+'-'+width+'.png'
    await page.setViewportSize({width,height:1800})
    await target.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
    await target.screenshot({path:out+'/'+file,animations:'disabled'})
    shots.push(file)
    await page.setViewportSize({width,height:900})
  }
  await lab.waitFor()
  await page.evaluate(()=>document.fonts.ready.then(()=>true))
  const inspect=async k=>{
    const expected=paths[k]
    const state=await lab.evaluate(el=>{
      const texts=(node,s)=>[...node.querySelectorAll(s)].map(t=>t.textContent.trim())
      return {
        selected:[...el.querySelectorAll('input')].map(n=>n.checked),
        ids:texts(el,'.record span'),targets:texts(el,'.record b').map(Number),
        items:[...el.querySelectorAll('.record')].map(n=>[...n.classList].filter(k=>k!=='record').join(' ')||'record'),
        start:texts(el,'.caption b').map(Number),
        steps:[...el.querySelectorAll('.step')].map(n=>({
          labels:texts(n,'.line > *'),values:texts(n,'dd'),weights:texts(n,'.compare b').map(Number),
          changed:!!n.querySelector('.changed')
        })),
        message:el.querySelector('[role=status]').textContent.trim(),
        dark:document.documentElement.classList.contains('dark')
      }
    })
    need(state.dark===(theme==='dark')&&eq(state.selected,[expected.clear,expected.skip]),'state '+JSON.stringify(state))
    need(eq(state.targets,[2,6,1,3,3,5,-1,1])&&eq(state.ids,Array.from({length:8},(_,n)=>n+' 号')),'targets')
    need(eq(state.start,[expected.skip?4:2,expected.clear?0:-4]),'start')
    need(eq(state.items,expected.skip?
      ['used','used','missed','missed','first','first','second','second']:
      ['used','used','first','first','second','second','record','record']),'pairs '+state.items)
    need(state.steps.length===2&&state.message.length>10,'step count')
    for(const [i,s] of state.steps.entries()){
      const row=expected.updates[i+1],base=paths[0].updates[i+1]
      need(eq(s.labels,['第 '+row.step+' 步',row.ids.join('、')+' 号']),'labels '+JSON.stringify(s))
      const values=[row.mean,row.gradient,row.momentum].map(String).concat(row.cursor===8?'已读完':row.cursor+' 号')
      need(eq(s.values,values)&&eq(s.weights,[row.weight,base.weight])&&s.changed===(row.weight!==base.weight),'numbers '+JSON.stringify(s))
    }
    states.push({k,...state})
  }
  await inspect(0)
  await clear.press('Space')
  await inspect(1)
  await skip.press('Space')
  await inspect(3)
  await shot(lab,'both')
  await clear.click()
  await inspect(2)
  await skip.click()
  await inspect(0)
  await shot(lab,'saved')
  await q.locator('summary').press('Enter')
  const answer=await q.innerText()
  need(['相同的 −2','4 和 6','权重升到 4','权重降到 2'].every(t=>answer.includes(t)),'answer')
  const blocks=main.locator('.language-python pre code')
  need(await blocks.count()===3,'snippets')
  for(const [i,expected] of [[0,code['resume_pair.py']],[2,code['read_boundary.py']]]){
    need((await blocks.nth(i).innerText()).trim()===expected.trim(),'listing '+i)
  }
  const tables=[]
  for(const hint of ['第 2 步样本编号','Lab72 目录']){
    const rows=await main.locator('table').filter({hasText:hint}).locator('tbody tr').evaluateAll(tr=>tr.map(r=>[...r.cells].map(t=>t.textContent.trim())))
    tables.push(rows)
  }
  need(eq(tables[0],paths.map(p=>[p.label,p.updates[1].ids.join('、'),...p.updates.slice(1).map(r=>String(r.weight))])),'paths')
  need(eq(tables[1],[['reference-v1','failed','2','0','0'],['reference-linux-v1','complete','2','2','2']]),'counts')
  for(let size=16;size<=22;size++){
    const view=await lab.evaluate((el,size)=>{
      document.documentElement.style.setProperty('--ev-doc-font-size',size+'px')
      const q=document.querySelector('main details.check-question[open]')
      const boxes=[el,q,...el.querySelectorAll('.line,.step,.compare,.choices label,.record,dd,.caption')]
      return {size,font:getComputedStyle(document.querySelector('main p')).fontSize,doc:document.documentElement.scrollWidth,
        overflow:boxes.filter(n=>n.scrollWidth>n.clientWidth+1).map(n=>n.className),
        height:Math.min(...[...el.querySelectorAll('label')].map(n=>n.getBoundingClientRect().height))}
    },size)
    need(view.font===size+'px'&&!view.overflow.length&&view.doc===width&&view.height>=44,'layout '+JSON.stringify(view))
    layouts.push(view)
  }
  await main.locator('a[href="#resume-cursor"]').filter({hasText:'用一个权重'}).click()
  await page.waitForURL(url+'#resume-cursor')
  await main.locator('a[href="#resume-records"]').filter({hasText:'核对实际记录'}).click()
  await page.waitForURL(url+'#resume-records')
  const [download]=await Promise.all([page.waitForEvent('download'),main.getByRole('link',{name:'第十二编训练系统实验包',exact:true}).click()])
  await download.saveAs(work+'/training-systems.zip')
  await main.getByRole('link',{name:'检查点与训练恢复',exact:true}).first().click()
  await page.waitForURL('**/checkpoints-and-resume#*')
  await main.locator('#漏一项状态-具体从哪一步分开').waitFor()
  const linked=decodeURI(page.url())
  await page.goBack()
  await lab.waitFor()
  await inspect(0)
  return {width,theme,states,shots,layouts,tables,errors,linked,download:download.suggestedFilename(),browser:await page.evaluate(()=>navigator.userAgent)}
}
