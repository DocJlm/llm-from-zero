async page => {
  const {root, jobs} = __CONFIG__
  const cases=[], errors=[]
  page.on('pageerror',e=>errors.push(e.message))
  await page.setViewportSize({width:320,height:900})
  await page.emulateMedia({colorScheme:'dark',reducedMotion:'reduce'})
  for (const [slug, label, target, id, asset, selector] of jobs) {
    for (const action of ['wait','wheel','keyboard']) {
      let delayed=0, release
      const gate=new Promise(resolve=>{release=resolve})
      const filter='**/chunks/'+asset+'.*.js'
      await page.route(filter,async route=>{
        delayed++
        await gate
        await route.continue()
      })
      const measure=async()=>page.evaluate(({id,selector})=>{
        const d=document.getElementById(id)
        const r=d.getBoundingClientRect()
        return {focused:document.activeElement===d,loaded:!!document.querySelector(selector),
          top:Math.round(r.top),y:Math.round(scrollY),
          visible:r.top>=0 && r.bottom<=innerHeight && d.contains(document.elementFromPoint(r.left+16,r.top+r.height/2))}
      },{id,selector})
      try {
        await page.goto(root+slug)
        await page.waitForFunction(()=>document.querySelector('#app')?.__vue_app__)
        const a=page.locator('main p').getByRole('link',{name:label,exact:true})
        await a.focus()
        await a.press('Enter')
        await page.waitForURL(url=>decodeURI(url.href)===root+target+'#'+id)
        await page.waitForFunction(id=>document.getElementById(id)===document.activeElement,id,{timeout:10000})
        await page.waitForTimeout(320)
        const initial=await measure()
        if (action==='wheel') {
          await page.mouse.move(170,560)
          await page.mouse.wheel(0,425)
        }
        if (action==='keyboard') await page.keyboard.press('PageDown')
        await page.waitForTimeout(380)
        const before=await measure()
        release()
        await page.locator(selector).first().waitFor({timeout:12000})
        await page.waitForTimeout(600)
        const after=await measure()
        cases.push({slug,label,target,id,asset,action,delayed,initial,before,after})
      } finally {
        release()
        await page.unroute(filter)
      }
    }
  }
  return {cases,errors}
}
