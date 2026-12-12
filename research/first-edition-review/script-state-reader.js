async page=>{
  const {root,work,mode}=__CONFIG__
  const lesson='course/01-understanding-models/model-and-product'
  const lab='labs/script-state',paper='papers/eliza'
  const errors=[],cases=[],visits=[]
  const ensure=(ok,msg)=>{if(!ok)throw Error(JSON.stringify(msg))}
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  page.on('response',r=>{if(r.status()>=400)errors.push([r.status(),r.url()])})
  await page.emulateMedia({reducedMotion:'reduce'})
  const sample=async()=>page.locator('main .script-state').evaluate(el=>{
    const rows=[...el.querySelectorAll('.queue')]
    const names=nodes=>[...nodes].map(n=>n.textContent.trim().split(/\s/)[0])
    return {steps:rows.map(row=>names(row.children)),winner:names(el.querySelectorAll('.won'))[0],
      rejected:names(el.querySelectorAll('.skipped')),slot:el.querySelector('.slot').textContent,
      text:el.querySelector('.reply').textContent,overflow:el.scrollWidth-el.clientWidth,
      viewport:document.documentElement.scrollWidth-innerWidth}
  })
  const jump=async (slug,anchor)=>{
    const href=new URL(root+slug+'#'+anchor).pathname+'#'+anchor
    const link=page.locator('main .vp-doc a[href="'+href+'"]').first()
    await link.click()
    await page.waitForURL(root+slug+'#'+anchor)
    await page.locator('main #'+anchor).waitFor()
    await page.waitForTimeout(420)
    const state=await page.evaluate(id=>{
      const h=document.getElementById(id),r=h.getBoundingClientRect()
      return {id,title:h.innerText.trim(),top:r.top,visible:r.top>50&&r.bottom<innerHeight,
        focused:h===document.activeElement,overflow:document.documentElement.scrollWidth-innerWidth}
    },anchor)
    ensure(state.visible&&state.focused&&!state.overflow,state)
    return state
  }
  for (const width of [320,390,1280]){
    await page.setViewportSize({width,height:920})
    await page.goto(root+lesson+'#same-input')
    await page.waitForTimeout(700)
    const into=await jump(lab,'choose-word')
    const widget=page.locator('main .script-state')
    await widget.waitFor()
    const choose=widget.locator('select')
    const controls=widget.locator('input')
    const send=widget.getByRole('button',{name:'再发同一句'})
    const reset=widget.getByRole('button',{name:'回到第一句'})
    await widget.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
    await page.evaluate(()=>document.fonts.ready.then(()=>true))
    await page.waitForTimeout(240)
    await page.screenshot({path:work+'/'+mode+'-'+width+'.png'})
    for(const scene of ['exhibit','badge','drawing']){
      await choose.selectOption(scene)
      for(const my of [2,5])for(const sort of [false,true]){
        for (const [i,flag] of [sort,my===5].entries()){
          const control=controls.nth(i)
          if(await control.isChecked()!==flag)await control.press('Space')
        }
        const turns=[await sample()]
        for(let i=0;i<3;i++){
          await send.press('Enter')
          turns.push(await sample())
        }
        await reset.press('Enter')
        const initial=await sample()
        ensure(JSON.stringify(initial)===JSON.stringify(turns[0]),{width,scene,my,sort,initial,first:turns[0]})
        cases.push({width,scene,my,sort,turns})
      }
    }
    await page.locator('main .vp-doc h1 ~ details').first().locator('summary').press('Enter')
    const opened=await page.locator('main .vp-doc h1 ~ details[open]').count()
    const math=await page.locator('main .vp-doc .katex-display').count()
    const bad=await page.locator('main .vp-doc .katex-error').count()
    ensure(opened===1&&math>0&&!bad,{opened,math,bad})
    if(width===390){
      const download=page.waitForEvent('download')
      await page.locator('main a[href$="/script-state/script-state.zip"]').click()
      await (await download).saveAs(work+'/'+mode+'.zip')
    }
    const source=await jump(paper,'two-ranks')
    const back=await jump(lab,'change-number')
    await page.goto(root+'models/gpt-early')
    await page.waitForTimeout(650)
    const gpt=await jump(paper,'which-memory')
    visits.push({width,into,source,back,gpt,opened,math})
  }
  return {errors,visits,cases}
}
