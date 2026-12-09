async page=>{
  const {url,width,theme}=__CONFIG__
  const errors=[],checks=[]
  const need=(ok,msg)=>{if(!ok)throw Error(msg)}
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  await page.setViewportSize({width,height:900})
  await page.emulateMedia({colorScheme:theme,reducedMotion:'reduce'})
  const a='image-diffusion',b='latent-image-generation',c='flow-matching'
  const check=async(name,first)=>{
    await page.waitForURL(url+name)
    await page.waitForFunction(target=>document.querySelectorAll('main .katex-mathml').length===target,
      ({[a]:609,[b]:796,[c]:801})[name],{timeout:20000})
    if(name===a)await page.waitForFunction(()=>document.querySelectorAll('main .diffusion-lab').length===7)
    await page.evaluate(()=>document.fonts.ready.then(()=>true))
    const row=await page.evaluate(async({name,first})=>{
      const doc=new DOMParser().parseFromString(await (await fetch(location.href)).text(),'text/html')
      const spans=root=>[...root.querySelectorAll('main span.katex')].map(el=>{
        const p=el.parentElement
        return (p.classList.contains('katex-display')?p:el).outerHTML
      })
      const rendered=spans(document),original=spans(doc)
      const mismatches=rendered.flatMap((s,i)=>original[i]===s?[]:[i])
      const displays=[...document.querySelectorAll('main .katex-display')]
      const scrollable=displays.filter(el=>el.scrollWidth>el.clientWidth+1)
      const accessible=displays.every(el=>el.getAttribute('role')==='group'&&el.tabIndex===0&&el.getAttribute('aria-label'))
      const hash=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(JSON.stringify(rendered)))
      const resources=performance.getEntriesByType('resource').filter(r=>r.name.includes('_'+name+'.md.')&&r.name.endsWith('.js'))
          .map(r=>({file:r.name.split('/').at(-1),encoded:r.encodedBodySize,decoded:r.decodedBodySize}))
      return {name,first,count:rendered.length,original:original.length,mismatches,display:displays.length,
        accessible,scrollable:scrollable.length,resources,overflow:document.documentElement.scrollWidth>innerWidth,
        sha256:[...new Uint8Array(hash)].map(n=>n.toString(16).padStart(2,'0')).join('')}
    },{name,first})
    need(row.accessible&&row.original===row.count&&!row.mismatches.length&&!row.overflow,JSON.stringify(row).slice(0,520))
    need(row.resources.some(r=>r.file.endsWith('.lean.js')===first&&r.decoded>0),'resource '+JSON.stringify(row))
    checks.push(row)
  }
  const visit=async name=>{await page.goto(url+name);await check(name,true)}
  const follow=async name=>{
    await page.locator('main a[href$="/16-multimodal/'+name+'"]').first().click()
    await check(name,false)
  }
  await visit(a)
  const scroll=await page.evaluate(()=>[...document.querySelectorAll('main .katex-display')]
    .findIndex(el=>el.scrollWidth>el.clientWidth+50&&!el.closest('details')))
  if(scroll>=0){
    const box=page.locator('main .katex-display').nth(scroll)
    await box.focus()
    await box.press('ArrowRight')
    await page.waitForFunction(i=>document.querySelectorAll('main .katex-display')[i].scrollLeft>0,scroll,{timeout:4500})
  }
  if(width===320)need(scroll>=0,'expected a wide formula')
  await follow(b)
  await page.goBack()
  await check(a,false)
  await visit(b)
  await follow(c)
  await visit(c)
  return {width,theme,errors,checks,keyboardIndex:scroll,browser:await page.evaluate(()=>navigator.userAgent)}
}
