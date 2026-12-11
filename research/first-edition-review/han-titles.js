async page=>{
  const {root,checks,work}=__CONFIG__
  const cases=[], errors=[]
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  await page.emulateMedia({reducedMotion:'reduce'})
  for(const width of [320,390,1280]){
    await page.setViewportSize({width,height:900})
    for(const [n,[query,target]] of checks.entries()){
      await page.goto(root)
      await page.waitForFunction(()=>document.querySelector('#app')?.__vue_app__)
      await page.getByRole('button',{name:'搜索教程'}).click()
      const panel=page.locator('.VPLocalSearchBox')
      await panel.locator('input[type=search]').fill(query)
      const first=panel.locator('a.result').first()
      await first.waitFor()
      const top=await first.evaluate(a=>decodeURI(a.href))
      if(top!==root+target)throw Error(query+' '+top)
      if(!n){
        await page.evaluate(()=>document.fonts.ready.then(()=>true))
        await page.waitForTimeout(360)
        await page.screenshot({path:work+'/search-'+width+'.png'})
      }
      await first.press('Enter')
      await page.waitForURL(url=>decodeURI(url.href)===root+target)
      const id=target.split('#')[1]
      await page.waitForFunction(id=>{
        const h=document.getElementById(id)
        if(!h||!h.matches('main h2,main h3'))return false
        const r=h.getBoundingClientRect()
        return r.top>=0 && r.bottom<=innerHeight && h.contains(document.elementFromPoint(r.left+14,r.top+r.height/2))
      },id)
      await page.waitForTimeout(500)
      const state=await page.evaluate(id=>{
        const h=document.getElementById(id),r=h.getBoundingClientRect()
        return {title:h.innerText.trim(),visible:r.top>=0&&r.bottom<=innerHeight&&h.contains(document.elementFromPoint(r.left+14,r.top+r.height/2)),
                page:document.documentElement.scrollWidth,focused:h===document.activeElement}
      },id)
      cases.push({query,target,width,...state})
    }
  }
  return {cases,errors}
}
