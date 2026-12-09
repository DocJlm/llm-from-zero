async page=>{
  const {root,slugs}=__CONFIG__
  const slug=slugs[1],url=root+'/'+slug
  const errors=[]
  page.on('pageerror',e=>errors.push(e.message))
  await page.setViewportSize({width:360,height:860})
  await page.emulateMedia({reducedMotion:'reduce'})
  await page.goto(url+'.html?from=reading')
  const p=page.locator('main .vp-doc p').filter({hasText:'假设真实速度恒为1，学习到的速度却恒'})
  async function ready(){
    await page.waitForFunction(()=>document.querySelectorAll('main .flow-lab').length===6)
    await page.evaluate(()=>document.fonts.ready.then(()=>true))
    await page.waitForTimeout(500)
  }
  const sample=async i=>p.evaluate((el,old)=>{
    const nodes=[...el.parentElement.children],r=el.getBoundingClientRect()
    return {labs:document.querySelectorAll('main .flow-lab').length,
      index:nodes.indexOf(el),ordinal:nodes.filter(n=>n.tagName==='P').indexOf(el),
      top:r.top,height:r.height,y:scrollY,excerpt:el.textContent.trim().slice(0,18),
      previousIndexText:old===null?null:nodes[old]?.textContent.trim().slice(0,18)}
  },i)
  await ready()
  await p.evaluate(el=>{
    const r=el.getBoundingClientRect()
    scrollBy({top:r.top+r.height*.25-128,behavior:'instant'})
  })
  await page.waitForTimeout(400)
  const initial=await sample(null)
  await page.goto(root+'/reading')
  const link=page.locator('main .reading-library ol a[href$="/'+slug+'"]')
  await link.waitFor()
  let release
  const hold=new Promise(r=>{release=r})
  const requests=[]
  await page.route('**/chunks/FlowMatchingLab.*.js',async route=>{
    requests.push(new URL(route.request().url()).pathname)
    await hold
    await route.continue()
  })
  await link.click()
  await page.waitForURL(url)
  await p.waitFor()
  await page.waitForTimeout(850)
  const held=await sample(initial.index)
  release()
  await ready()
  const final=await sample(initial.index)
  return {initial,held,final,requests,errors,screens:[]}
}
