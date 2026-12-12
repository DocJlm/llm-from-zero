async page=>{
  const {root,work,mode}=__CONFIG__
  const lesson='course/08-data-pretraining/data-cleaning-dedup'
  const entry='course/08-data-pretraining/data-provenance'
  const evalPage='course/14-evaluation-reliability/test-contamination'
  const errors=[],visits=[]
  const ensure=(ok,detail)=>{ if (!ok)throw Error(JSON.stringify(detail)) }
  function watch(p) {
    p.on('pageerror',e=>errors.push(e.message))
    p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
    p.on('response',r=>{if(r.status()>=400)errors.push([r.status(),r.url()])})
  }
  watch(page)
  const ready=async p=>{
    await p.locator('main h1').first().waitFor()
    await p.evaluate(()=>document.fonts.ready.then(()=>true))
    await p.waitForTimeout(660)
  }
  async function jump(slug, id){
    const url=root+slug+'#'+id
    const a=page.locator('main .vp-doc a').filter({hasNot:page.locator('svg')})
    const order=await a.evaluateAll((nodes,key)=>nodes.findIndex(n=>decodeURI(n.href)===key),url)
    ensure(order>=0,'missing '+url)
    await a.nth(order).press('Enter')
    await page.waitForURL(u=>decodeURI(u.href)===url)
    await ready(page)
    return page.evaluate(id=>{
      const h=document.getElementById(id),r=h.getBoundingClientRect()
      return {id,focused:document.activeElement===h,visible:r.top>40&&r.bottom<innerHeight,
        top:r.top,width:document.documentElement.scrollWidth-innerWidth}
    },id)
  }
  async function view(box){
    return box.evaluate(el=>{
      const values=(n,q)=>[...n.querySelectorAll(q)].map(s=>s.innerText.trim())
      const rows=[...el.querySelectorAll('.pair')].map(pair=>({
        left:values(pair.querySelector('.card'), 'span,b'),
        right:values(pair.querySelectorAll('.card')[1], 'span,b'),
        same:pair.classList.contains('matched'), verdict:pair.querySelector('.verdict').innerText
      }))
      const width=(n)=>n.getBoundingClientRect()
      const crops=[el,...el.querySelectorAll('.modes,button,.note,.scores,.card,.pair,select,.tools')].filter(
        n=>n.scrollWidth>n.clientWidth+1||width(n).right>width(el).right+1||width(n).left<width(el).left-1)
      return {rows,counts:values(el,'.scores b'),pressed:values(el,'button[aria-pressed=true]'),
        note:el.querySelector('.note').innerText,option:el.querySelector('select')?.selectedIndex??-1,
        width:document.documentElement.scrollWidth-innerWidth,crops:crops.map(n=>n.className||n.tagName),
        dark:document.documentElement.classList.contains('dark'),touch:matchMedia('(pointer:coarse)').matches}
    })
  }
  const run=async(p,width,mobile)=>{
    const box=p.locator('main .parallel-cards')
    await box.waitFor()
    const press=async label=>{
      const b=box.getByRole('button',{name:label,exact:true})
      if(mobile)await b.tap()
      else await b.press('Enter')
    }
    const cases=[await view(box)]
    await press('按英文')
    const list=box.locator('select')
    const shots=[]
    for(let k=0;k<6;k++){
      await list.selectOption(String(k))
      cases.push(await view(box))
      if(k===2||k===4&&width===320){
        await box.evaluate(el=>el.scrollIntoView({behavior:'instant',block:'center'}))
        await p.waitForTimeout(230)
        const file=mode+'-cards-'+width+'-'+k+'.png'
        await box.screenshot({path:work+'/'+file,animations:'disabled'})
        shots.push(file)
      }
    }
    await press('按编号')
    cases.push(await view(box))
    await press('按英文')
    const again=await view(box)
    ensure(again.option===0&&JSON.stringify(again)===JSON.stringify(cases[1]),again)
    await press('按行号')
    ensure(JSON.stringify(await view(box))===JSON.stringify(cases[0]),'reset failed')
    const details=p.locator('main #paired-overlap ~ details').first()
    await details.locator('summary').press('Enter')
    const answer=await details.innerText()
    ensure(answer.includes('41 行')&&answer.includes('42 行'),answer)
    const table=await p.locator('main #paired-overlap ~ table').first().locator('tbody tr').evaluateAll(
      trs=>trs.map(tr=>[...tr.querySelectorAll('td')].map(td=>td.textContent.trim())))
    return {width,mobile,cases,shots,table}
  }
  await page.emulateMedia({reducedMotion:'reduce'})
  for (const width of [320,390,1280]){
    await page.setViewportSize({width,height:1000})
    await page.goto(root+entry)
    await ready(page)
    const into=await jump(lesson,'parallel-cards')
    const previous=page.locator('main .dedup-pair')
    const range=previous.getByRole('slider')
    const before=await range.inputValue()
    await range.press('Home')
    ensure((await range.inputValue())==='1','prior widget')
    const trial=await run(page,width,false)
    ensure((await range.inputValue())==='1','prior widget state was lost')
    if(width===390){
      const dl=page.waitForEvent('download')
      await page.locator('main a[href$="/parallel-pairs/parallel-pairs.zip"]').first().click()
      await (await dl).saveAs(work+'/'+mode+'.zip')
    }
    const out=await jump(evalPage,'_4-1-先说清比较单位')
    const back=await jump(lesson,'paired-overlap')
    await page.goto(root+entry)
    await ready(page)
    const archive=await jump(lesson,'test-order')
    visits.push({...trial,before,arrivals:[into,out,back,archive]})
  }
  const context=await page.context().browser().newContext({isMobile:true,hasTouch:true,viewport:{width:360,height:1080},
    deviceScaleFactor:2,locale:'zh-CN',colorScheme:'dark',reducedMotion:'reduce'})
  try{
    const p=await context.newPage()
    watch(p)
    await p.goto(root+lesson+'#parallel-cards')
    await ready(p)
    visits.push(await run(p,360,true))
  } finally { await context.close() }
  return {visits,errors}
}
