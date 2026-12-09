async page=>{
  const {root,slugs,phase,out}=__CONFIG__
  const errors=[],cases=[],screens=[]
  const need=(ok,why)=>{if(!ok)throw Error(why)}
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  await page.emulateMedia({reducedMotion:'reduce',colorScheme:'light'})
  const prefix='llm0-reading-bookmark:'
  const path=slug=>new URL(root+'/'+slug).pathname
  const visit=async url=>{
    const response=await page.goto(url)
    need(response.status()===200,'HTTP '+url)
    await settle()
  }
  async function settle(){
    await page.locator('main h1').waitFor()
    await page.evaluate(()=>document.fonts.ready.then(()=>true))
    await page.waitForTimeout(850)
  }
  const list=async slug=>{
    await visit(root+'/reading')
    const recent=page.locator('main .reading-library ol a')
    const links=await recent.evaluateAll(ns=>ns.map(n=>n.getAttribute('href')))
    const link=recent.filter({hasText:/./}).first()
    const count=links.filter(p=>p===path(slug)).length
    need(links.length===count&&count<=1,'unexpected links '+links)
    return {link,links}
  }
  const clean=async()=>{
    await visit(root+'/reading')
    await page.evaluate(p=>{
      for(const k of Object.keys(localStorage))if(k.startsWith(p))localStorage.removeItem(k)
    },prefix)
  }
  const read=async()=>page.evaluate(p=>Object.keys(localStorage).filter(k=>k.startsWith(p)).map(k=>{
    const {path,scrollY,position}=JSON.parse(localStorage.getItem(k))
    return {key:k.slice(p.length),path,scrollY,heading:position?.heading}
  }),prefix)
  const measure=async index=>page.evaluate(i=>{
    const block=document.querySelector('main .vp-doc h1').parentElement.children[i]
    const r=block.getBoundingClientRect()
    return {top:r.top,height:r.height,excerpt:block.textContent.trim().slice(0,18),fraction:(128-r.top)/r.height}
  },index)
  const capture=async name=>{
    const file=phase+'-'+name+'.png'
    await page.screenshot({path:out+'/'+file,animations:'disabled'})
    screens.push(file)
  }
  for(const width of [360,1280]){
    await page.setViewportSize({width,height:860})
    for(const [i,slug] of slugs.entries()){
      const suffix=['?via=class&week=3','.html?from=reading','?via=%E8%AF%BE%E5%A0%82','?p=1&p=2','?via=share','.html',''][i]
      await clean()
      const url=root+'/'+slug
      await visit(url+suffix)
      const reached=page.url().slice(root.length)
      const index=await page.evaluate(()=>{
        const all=[...document.querySelector('main .vp-doc h1').parentElement.children]
        const choices=all.filter(n=>n.tagName==='P'&&n.clientHeight>=26&&n.textContent.trim().length>=36)
        const chosen=choices[Math.floor(choices.length*.55)]
        const r=chosen.getBoundingClientRect()
        scrollBy({top:r.top+r.height*.25-128,behavior:'instant'})
        return all.indexOf(chosen)
      })
      await page.waitForTimeout(500)
      const before=await measure(index),stored=await read()
      need(Math.abs(before.fraction-.25)<.03&&stored.length===1&&stored[0].scrollY>0,'no passage '+slug+JSON.stringify({before,stored}))
      const {link,links}=await list(slug)
      if(i===0&&width===360){
        await page.locator('#recent-reading').evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
        await capture('recent')
      }
      let delta=null,reopened=null
      if(links.length){
        await link.click()
        await page.waitForURL(url)
        await settle()
        const after=await measure(index)
        need(before.excerpt===after.excerpt,'different paragraph')
        delta=Math.abs(after.top+after.height*before.fraction-128)
        await visit(url+'?via=other')
        const second=await measure(index)
        reopened=Math.abs(second.top+second.height*before.fraction-128)
      }
      cases.push({width,slug,suffix,reached,index,before,stored,links,delta,reopened,final:await read()})
    }
  }
  const slug=slugs[0],url=root+'/'+slug,key=path(slug)
  await page.setViewportSize({width:360,height:860})
  await clean()
  await page.evaluate(({prefix,key})=>{
    for(const [s,y,t] of [['',1250,1],['.html?old=yes',2090,3],['?first',1650,2]]){
      const path=key+s
      localStorage.setItem(prefix+path,JSON.stringify({version:1,path,section:'旧进度 '+t,scrollY:y,progress:t,updatedAt:t}))
    }
  },{prefix,key})
  const {link,links}=await list(slug)
  const legacy={links,label:await link.locator('..').locator('small').innerText()}
  await link.click()
  await page.waitForURL(url)
  await settle()
  legacy.at=await page.evaluate(()=>scrollY)
  const id=await page.locator('main h2[id]').nth(2).getAttribute('id')
  await visit(url+'?via=lesson#'+encodeURIComponent(id))
  const anchor=await page.evaluate(h=>({id:h,top:document.getElementById(h).getBoundingClientRect().top,y:scrollY}),id)
  return {errors,cases,legacy,anchor,screens}
}
