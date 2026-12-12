async page => {
  const {root,shot}=__CONFIG__
  const errors=[], cases=[], rapid=[], anchors=[]
  const prefix='llm0-reading-bookmark:'
  const library=root+'/reading'
  const designs='labs/preserve-edits'
  const course='course/16-multimodal/unified-multimodal'
  const check=(ok,label)=>{ if(!ok)throw Error(label) }
  page.on('pageerror',e=>errors.push(e.message))
  page.on('response',r=>{if(r.status()>=400)errors.push([r.status(),r.url()])})
  page.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  await page.emulateMedia({reducedMotion:'reduce'})
  const ready=async()=>{
    await page.locator('main h1').waitFor()
    if(page.url().includes(course)){
      await page.waitForFunction(()=>document.querySelectorAll('main .um-lab').length===6)
      await page.locator('main .uni-results .record').waitFor()
    }
    await page.evaluate(()=>document.fonts.ready.then(()=>true))
    await page.waitForTimeout(750)
  }
  const fresh=async (slug,width)=>{
    await page.goto(library)
    await page.evaluate(p=>{
      for(const k of Object.keys(localStorage))if(k.startsWith(p))localStorage.removeItem(k)
    },prefix)
    await page.setViewportSize({width,height:860})
    await page.goto(root+'/'+slug+'?via=class')
    await ready()
  }
  const read=slug=>page.evaluate(key=>JSON.parse(localStorage.getItem(key)),prefix+new URL(root+'/'+slug).pathname)
  const measure=(index,p,select=false)=>page.evaluate(({index,p,select})=>{
    const root=document.querySelector('main .vp-doc h1').parentElement
    const boxes=[...root.children].filter(el=>el.tagName==='DETAILS')
    const box=boxes[index]
    if(select)box.querySelector('summary').click()
    const para=box.querySelectorAll(':scope > p')[p]
    const r=para.getBoundingClientRect()
    if(select)scrollBy({top:r.top+r.height*.25-128,behavior:'instant'})
    return {text:para.textContent.trim(),top:r.top,height:r.height,
      open:boxes.flatMap((b,i)=>b.open?[i]:[]),title:box.querySelector('summary').textContent}
  },{index,p,select})
  for(const [slug,index,p] of [[designs,0,20],['labs/beat-preservation',6,21],[course,4,15]]){
    for(const [from,to] of [[1280,360],[360,768],[768,1280]]){
      await fresh(slug,from)
      await measure(index,p,true)
      await page.waitForTimeout(600)
      const before=await measure(index,p), store=await read(slug)
      const fraction=(128-before.top)/before.height
      check(Math.abs(fraction-.25)<.03 && store?.position?.tag==='DETAILS','invalid start '+JSON.stringify({slug,p,from,before,store}))
      await page.goto(library)
      await page.setViewportSize({width:to,height:860})
      await page.locator('main .reading-library ol a[href$="/'+slug+'"]').click()
      await page.waitForURL(root+'/'+slug)
      await ready()
      const after=await measure(index,p)
      const delta=Math.abs(after.top+fraction*after.height-128)
      const same=after.text===before.text
      const ok=same&&after.open.length===1&&after.open[0]===index&&after.top<=128&&after.top+after.height>128&&delta<=2
      const row={slug,index,p,from,to,title:before.title,excerpt:before.text.slice(0,20),fraction,
        inner:!!store.position.inside,open:after.open,same,top:after.top,height:after.height,delta,ok}
      if(slug===designs&&to===360)await page.screenshot({path:shot})
      if(from===768){
        if(after.open.includes(index)){
          await page.evaluate(i=>document.querySelectorAll('main .vp-doc h1 ~ details')[i].querySelector('summary').click(),index)
          await page.waitForTimeout(500)
          await page.reload()
          await ready()
        }
        row.closed=(await measure(index,p)).open.length===0&&!(await read(slug))?.position?.inside
      }
      cases.push(row)
    }
  }
  for(const method of ['link','pagehide']){
    await fresh(designs,1280)
    const before=await read(designs)
    const target=await page.evaluate(async ({library,method})=>{
      const paras=document.querySelectorAll('main .vp-doc h1 ~ p')
      const node=paras[Math.floor(paras.length/2)]
      const event=new Promise(resolve=>window.addEventListener('scroll',resolve,{once:true}))
      scrollBy({top:node.getBoundingClientRect().top-120,behavior:'instant'})
      await event
      const target=scrollY
      if(method==='link')document.querySelector('a[href="'+new URL(library).pathname+'"]').click()
      else location.assign(library)
      return target
    },{library,method})
    await page.waitForURL(library)
    await page.locator('main .reading-library').waitFor()
    const saved=await read(designs)
    check(target>500&&before.scrollY===0,'invalid scroll')
    rapid.push({method,target,saved:saved.scrollY,ok:Math.abs(target-saved.scrollY)<=1})
  }
  for(const inside of [false,true]){
    await fresh(designs,360)
    await measure(0,20,true)
    await page.waitForTimeout(500)
    const id=await page.evaluate(inside=>document.querySelector(inside?'main .vp-doc h1 ~ details h3':'main .vp-doc h1 ~ h2').id,inside)
    await page.goto(library)
    await page.goto(root+'/'+designs+'#'+encodeURIComponent(id))
    await ready()
    const pos=await page.evaluate(id=>{
      const r=document.getElementById(id).getBoundingClientRect()
      return {top:r.top,height:r.height,open:document.querySelectorAll('main .vp-doc h1 ~ details[open]').length}
    },id)
    anchors.push({inside,id,...pos,ok:pos.open===Number(inside)&&pos.height>0&&pos.top>=75&&pos.top<=170})
    if(!inside){
      const linked=await page.evaluate(()=>{
        const h=document.querySelector('main .vp-doc h1 ~ details h3')
        h.querySelector('a.header-anchor').click()
        return h.id
      })
      await page.waitForTimeout(650)
      const check=await page.evaluate(id=>{
        const h=document.getElementById(id)
        return {open:h.parentElement.open,top:h.getBoundingClientRect().top,focused:h===document.activeElement}
      },linked)
      anchors.push({inside:true,samePage:true,id:linked,...check,ok:check.open&&check.focused&&check.top>=60&&check.top<=170})
    }
  }
  return {errors,cases,rapid,anchors}
}
