async page=>{
  const {root}=__CONFIG__, checks=[],errors=[]
  const url=root+'/resources/memory-ledger',path=new URL(url).pathname
  const key='llm0-reading-bookmark:'+path
  const need=(ok,why)=>{if(!ok)throw Error(why)}
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  await page.emulateMedia({reducedMotion:'reduce'})
  const target=page.locator('main .vp-doc p').filter({hasText:'按上表，1B 模型仅这些状态'})
  const measure=async()=>{
    await target.waitFor()
    await page.evaluate(()=>document.fonts.ready.then(()=>true))
    await page.waitForTimeout(620)
    return target.evaluate(p=>{
      const r=p.getBoundingClientRect(),css=getComputedStyle(p)
      return {width:innerWidth,scrollY,top:r.top,height:r.height,font:css.fontSize,line:css.lineHeight}
    })
  }
  for(const width of [360,1280]){
    await page.setViewportSize({width,height:860})
    await page.goto(url)
    await measure()
    await target.evaluate(p=>{
      const r=p.getBoundingClientRect()
      scrollBy({top:r.top+.62*r.height-128,behavior:'instant'})
    })
    const before=await measure()
    const stored=await page.evaluate(k=>JSON.parse(localStorage.getItem(k)),key)
    const fraction=(128-before.top)/before.height
    need(stored?.position?.tag==='P'&&Math.abs(stored.position.fraction-fraction)<.001,'landmark '+JSON.stringify(stored))
    await page.goto(root+'/reading')
    const link=page.locator('main .reading-library ol a[href$="/resources/memory-ledger"]')
    await link.waitFor()
    await page.getByRole('button',{name:'阅读设置',exact:true}).click()
    const sliders=page.locator('#reading-preferences input[type="range"]')
    for(const i of [0,1])await sliders.nth(i).press(width===360?'End':'Home')
    await page.keyboard.press('Escape')
    await link.click()
    await page.waitForURL(url)
    const after=await measure()
    const delta=Math.abs(after.top+fraction*after.height-128)
    need(delta<=2&&before.font!==after.font&&before.height!==after.height,'changed layout '+JSON.stringify({before,after,delta}))
    need(after.font===(width===360?'22px':'16px')&&Math.abs(parseFloat(after.line)-(width===360?48.4:24))<.1,'settings '+JSON.stringify(after))
    checks.push({before,after,delta})
  }
  // Test the original v1 storage format and an invalid optional field in this throwaway session.
  for(const [kind,y] of [['old',1546],['invalid',2032]]){
    await page.goto(root+'/reading')
    await page.locator('main .reading-library ol a').first().waitFor()
    await page.evaluate(({key,path,kind,y})=>{
      const b={path,version:1,title:'旧位置测试',section:'',scrollY:y,progress:20,updatedAt:Date.now()}
      if(kind==='invalid')b.position={tag:'P',ordinal:-1,heading:'gone',fraction:8,gap:0}
      localStorage.setItem(key,JSON.stringify(b))
    },{key,path,kind,y})
    await page.goto(url)
    const after=await measure()
    need(Math.abs(after.scrollY-y)<=1,kind+' '+JSON.stringify(after))
    checks.push({kind,expected:y,observed:after.scrollY})
  }
  return {checks,errors}
}
