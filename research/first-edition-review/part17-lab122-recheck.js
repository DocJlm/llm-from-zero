async page=>{
  const {entry,guide,width,theme,shots,work,records,paths}=__CONFIG__
  const errors=[],captures=[],files=[],states=[]
  const eq=(a,b,k)=>{if(JSON.stringify(a)!==JSON.stringify(b))throw Error(k+' '+JSON.stringify([a,b]).slice(0,600))}
  page.on('pageerror',e=>errors.push(String(e)))
  page.on('console',m=>{if(/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  const size=height=>page.setViewportSize({width,height})
  await size(900)
  await page.emulateMedia({colorScheme:theme,reducedMotion:'reduce'})
  await page.goto(entry+'#answer-pairs',{waitUntil:'load'})
  const box=page.locator('.answer-pairs')
  await box.waitFor()
  await page.evaluate(()=>document.fonts.ready.then(()=>true))
  eq(await page.locator('html').evaluate(el=>el.classList.contains('dark')),theme==='dark','theme')
  const fit=async()=>{
    const spill=await page.evaluate(()=>document.documentElement.scrollWidth)
    if(spill>width)throw Error('page width '+spill)
  }
  const shot=async(label)=>{
    const name=label+'-'+width+'.png'
    await size(2300)
    await box.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
    await box.screenshot({path:shots+'/'+name,animations:'disabled'})
    await size(900)
    captures.push(name)
  }
  const model=box.getByLabel('适配模型'), split=box.getByLabel('旧题材料'), task=box.getByLabel('旧任务')
  const mode=key=>box.locator('[data-unit='+key+']')
  const reset=()=>box.getByRole('button',{name:'复位',exact:true}).press('Enter')
  const fact=id=>box.locator('[data-parent='+id+']')
  const answers=()=>box.locator('.answers .original code').allTextContents()
  eq(await answers(),[100,111,111,111].map(value=>JSON.stringify({status:'ok',value})),'100 outputs')
  await fact('g011').click()
  eq(await answers(),[100,111,111,111].map(value=>JSON.stringify({status:'ok',value})),'111 outputs')
  eq(await box.locator('.target b').textContent(),'111','111 truth')
  await reset()
  eq(await fact('g000').locator('[aria-hidden=true]').textContent(),'▾','expanded triangle')
  eq(await fact('g001').locator('[aria-hidden=true]').textContent(),'▸','collapsed triangle')
  const body=await page.locator('main').innerText()
  if(!body.includes('22,720 个参数')||!body.includes('按全局目标数归一化'))throw Error('DDP update missing')
  await shot('questions')
  for(const c of records.cases){
    await model.selectOption(c.model)
    await split.selectOption(c.split)
    await task.selectOption(c.task)
    for(const key of ['question','at_least_one','both']){
      await mode(key).click()
      const val=await box.evaluate(el=>{
        const many=sel=>Array.from(el.querySelectorAll(sel),e=>e.textContent)
        const over=[el,...el.querySelectorAll('select,.line,.answers,code,.repeat,.units button')].filter(e=>e.scrollWidth>e.clientWidth+1).map(e=>e.tagName)
        return {mode:el.querySelector('[data-unit][aria-pressed=true]').dataset.unit,
          totals:many('[data-side]'),cells:many('[data-cell]'),retention:el.querySelector('.retention').textContent,
          groups:[...el.querySelectorAll('.fact')].map(b=>[b.dataset.parent,[...b.querySelectorAll('[data-pair]')].map(s=>s.dataset.pair)]),over}
      })
      const r=c[key], unit=key==='question'?'题':'组'
      eq(val.mode,key,'mode')
      eq(val.totals,[r.before,r.after].map(n=>n+' / '+r.n+' '+unit),'totals')
      const columns=['kept','lost','gained','neither']
      eq(val.cells,columns.map(k=>String(r[k].length)),'four cells')
      eq(val.over,[],'overflow')
      eq(val.retention,r.before===0?'保持率无法计算。基座答对 0 '+unit+'，没有可用的分母。':
        '基座答对的 '+r.before+' '+unit+'中，保留 '+r.kept.length+' '+unit+'，保持率为 '+r.kept.length+'/'+r.before+'。','retention')
      const expected=records.groups.filter(g=>g.task===c.task&&g.split===c.split)
      eq(val.groups,expected.map(g=>[g.parent,(key==='question'?[g.ids.a,g.ids.b]:[g.parent]).map(id=>columns.find(k=>r[k].includes(id)))]),'grouped ids')
      if(c.model==='lora-17081'&&c.split==='train'&&c.task==='copy'&&key==='both'){
        eq(await box.locator('.repeat code').textContent(),'{"status":"ok","value":111}','repetition')
        await fact('g011').click()
        await shot('both')
      }
      await fit()
      states.push([c.model,c.split,c.task,key])
    }
  }
  await reset()
  eq(await box.locator('select').evaluateAll(els=>els.map(e=>e.value)),['lora-17081','train','copy'],'reset')
  eq(await mode('question').getAttribute('aria-pressed'),'true','rule reset')
  eq(await fact('g000').getAttribute('aria-expanded'),'true','detail reset')
  const old=page.locator('[data-capability-mode=retention]')
  await old.locator('xpath=ancestor::details[1]/summary').click()
  await old.waitFor()
  const ids=[]
  for(const cell of ['lost','gained','kept','neither']){
    await old.locator('[data-cell='+cell+']').click()
    ids.push(await old.locator('select').last().inputValue())
  }
  eq(ids.slice(0,3),['g000-copy-complete-a','g011-copy-complete-a','g011-copy-complete-b'],'old viewer')
  const outcome=page.locator('[data-capability-mode=outcomes]')
  await outcome.locator('select').first().selectOption('lora-17081')
  await outcome.locator('select').last().selectOption('confirmation')
  eq(await outcome.locator('.cap-outcomes strong').allTextContents(),['17','0','23','0','0','0','0'],'old outcomes')
  await fit()
  const follow=async(url,fragment)=>{
    await page.locator('a[href$="'+url.split('/').at(-1)+fragment+'"]').first().click()
    await page.waitForURL(url+fragment)
    await page.locator(fragment).waitFor()
    await fit()
  }
  await follow(guide,'#pair-reader')
  for(const name of paths){
    const [dl]=await Promise.all([page.waitForEvent('download'),page.locator('a[href$="/'+name+'"]').first().click()])
    eq(dl.suggestedFilename(),name,'archive')
    await dl.saveAs(work+'/'+name)
    files.push(name)
  }
  await follow(entry,'#answer-pairs')
  return {width,theme,errors,captures,files,states:states.length,legacyIds:ids}
}
