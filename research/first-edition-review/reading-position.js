async page=>{
  const {root,slugs,phase,out}=__CONFIG__
  const errors=[],checks=[],shots=[]
  const need=(ok,reason)=>{if(!ok)throw new Error(reason)}
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  await page.emulateMedia({reducedMotion:'reduce',colorScheme:'light'})
  const viewport=width=>page.setViewportSize({width,height:860})
  const settle=async()=>{
    await page.locator('main h1').waitFor()
    if(page.url().endsWith('/image-diffusion')){
      await page.waitForFunction(()=>document.querySelectorAll('main .diffusion-lab').length===7)
    }
    await page.evaluate(()=>document.fonts.ready.then(()=>true))
    await page.waitForTimeout(950)
  }
  const measure=async index=>page.evaluate(i=>{
    const root=document.querySelector('main .vp-doc h1').parentElement
    const block=Array.from(root.children).filter(n=>n.tagName==='P')[i]
    let h=block
    while(h&&!h.matches('h1[id],h2[id],h3[id]'))h=h.previousElementSibling
    const headings=Array.from(root.children).filter(x=>x.matches('h1[id],h2[id],h3[id]'))
    const visible=headings.filter(x=>x.getBoundingClientRect().top<=129).at(-1)
    const r=block.getBoundingClientRect()
    return {scrollY,docHeight:document.documentElement.scrollHeight,width:innerWidth,
      heading:h?.id,at:visible?.id,top:r.top,height:r.height,excerpt:block.textContent.trim().slice(0,28),
      fraction:(128-r.top)/r.height,visible:r.bottom>128&&r.top<=128,
      font:getComputedStyle(block).fontSize}
  },index)
  const snap=async name=>{
    const file=phase+'-'+name+'.png'
    await page.screenshot({path:out+'/'+file,animations:'disabled'})
    shots.push(file)
  }
  for(const [from,to] of [[1280,360],[320,1280],[360,360]]){
    for(const [k,slug] of slugs.entries()){
      await viewport(from)
      const url=root+'/'+slug
      await page.goto(url)
      await settle()
      const index=await page.evaluate(()=>{
        const root=document.querySelector('main .vp-doc h1').parentElement
        const children=Array.from(root.children)
        const options=children.filter(p=>p.tagName==='P'&&p.textContent.trim().length>=36&&p.clientHeight>25)
        const target=options[Math.floor(options.length*0.58)]
        if(!target)throw Error(location.pathname+' no target')
        const r=target.getBoundingClientRect()
        scrollBy({top:r.top+r.height*0.25-128,behavior:'instant'})
        return children.filter(n=>n.tagName==='P').indexOf(target)
      })
      await page.waitForTimeout(400)
      const before=await measure(index)
      need(before.visible&&Math.abs(before.fraction-.25)<.025,'target '+JSON.stringify(before))
      await page.goto(root+'/reading')
      await viewport(to)
      const link=page.locator('main .reading-library ol a[href$="/'+slug+'"]')
      await link.waitFor({timeout:6000})
      const shown=await link.locator('..').locator('small').innerText()
      await link.click()
      await page.waitForURL(url)
      await settle()
      const after=await measure(index)
      const delta=Math.abs(after.top+before.fraction*after.height-128)
      need(before.excerpt===after.excerpt,'target changed '+JSON.stringify({slug,index,before,after}))
      if(k===0&&from===1280)await snap('narrow')
      checks.push({slug,index,before,after,shown,delta,ok:delta<=2&&after.visible&&after.heading===after.at})
    }
  }
  return {errors,checks,shots}
}
