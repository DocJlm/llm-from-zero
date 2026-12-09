async page=>{
  const {root,slugs}=__CONFIG__
  const errors=[],cases=[]
  const ensure=(ok,why)=>{if(!ok)throw Error(why)}
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  await page.emulateMedia({reducedMotion:'reduce'})
  const measure=async (ordinal,select=false)=>page.evaluate(({ordinal,select})=>{
    const all=[...document.querySelector('main .vp-doc h1').parentElement.children]
    const ps=all.filter(n=>n.tagName==='P')
    if(ordinal===null){
      const choices=ps.filter(n=>n.clientHeight>=26&&n.textContent.trim().length>=36)
      ordinal=ps.indexOf(choices[Math.floor(choices.length*.55)])
    }
    const node=ps[ordinal],r=node.getBoundingClientRect()
    let h=node
    while(h&&!h.matches('h1[id],h2[id],h3[id]'))h=h.previousElementSibling
    if(select)scrollBy({top:r.top+r.height*.25-128,behavior:'instant'})
    return {ordinal,heading:h?.id,text:node.textContent.trim(),top:r.top,height:r.height}
  },{ordinal,select})
  for(const width of [360,1280]){
    await page.setViewportSize({width,height:860})
    for(const [i,slug] of slugs.entries()){
      const suffix=['?via=class&week=3','.html?from=reading','?via=%E8%AF%BE%E5%A0%82','?p=1&p=2','?via=share','.html',''][i]
      const url=root+'/'+slug
      const settle=async()=>{
        await page.locator('main h1').waitFor()
        if(slug===slugs[1]){
          await page.waitForFunction(()=>document.querySelectorAll('main .flow-lab').length===6)
          await page.locator('main .flow-points .plots').waitFor()
        }
        await page.evaluate(()=>document.fonts.ready.then(()=>true))
        await page.waitForTimeout(850)
      }
      await page.goto(root+'/reading')
      await page.evaluate(()=>{
        for(const k of Object.keys(localStorage))if(k.startsWith('llm0-reading-bookmark:'))localStorage.removeItem(k)
      })
      await page.goto(url+suffix)
      await settle()
      const {ordinal}=await measure(null,true)
      await page.waitForTimeout(500)
      const before=await measure(ordinal)
      const fraction=(128-before.top)/before.height
      ensure(Math.abs(fraction-.25)<.03,'invalid start '+slug)
      await page.goto(root+'/reading')
      const link=page.locator('main .reading-library ol a[href$="/'+slug+'"]')
      await link.waitFor()
      await link.click()
      await page.waitForURL(url)
      const checks=[]
      for(const entry of ['recent','direct']){
        if(entry==='direct')await page.goto(url+'?via=other')
        await settle()
        const now=await measure(ordinal)
        const delta=Math.abs(now.top+fraction*now.height-128)
        const sameText=now.text===before.text
        ensure(sameText&&before.heading===now.heading&&now.top<=128&&now.top+now.height>=128&&delta<=2,
               JSON.stringify({width,slug,ordinal,entry,sameText,delta,heading:now.heading}))
        checks.push({entry,sameText,delta,top:now.top,height:now.height})
      }
      cases.push({slug,suffix,width,ordinal,excerpt:before.text.slice(0,18),heading:before.heading,fraction,checks})
    }
  }
  return {errors,cases,screens:[]}
}
