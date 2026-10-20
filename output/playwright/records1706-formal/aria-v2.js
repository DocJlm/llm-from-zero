async page => {
  const checks=[],shots=[],assert=(v,m)=>{if(!v)throw Error(m)}
  const root=page.locator('[data-record-mode="resources"]')
  try{
    for(const [id,phrase,cost,markers] of [['unknown_end','最后确认到150秒','至少 480',1],['authored_confirmed_end_170','作者另设C在170秒释放','520',0]]){
      await root.getByRole('combobox').selectOption(id)
      const description=await root.locator('svg desc').textContent(),snapshot=await root.locator('svg').ariaSnapshot()
      assert(description.includes(phrase)&&snapshot.includes(phrase),'description updates with selected state')
      if(id!=='unknown_end')assert(!description.includes('之后仍未知')&&description.includes('不是新测量'),'known end not described as unknown')
      assert(await root.locator('.rr-open').count()===markers,'matching end marker')
      assert((await root.locator('.rr-devices dd').allTextContents())[1]===cost,'unchanged retained amount')
      checks.push({id,description,snapshot,cost,markers})
    }
    await root.evaluate(e=>scrollTo({top:scrollY+e.getBoundingClientRect().top-110,behavior:'instant'}))
    let path='output/playwright/records1706-formal/aria-v2-known-desktop.png';await page.screenshot({path,animations:'disabled'});shots.push(path)
    await page.setViewportSize({width:320,height:900})
    await page.waitForFunction(()=>document.querySelector('.VPSidebar').getBoundingClientRect().right<=1)
    await root.getByRole('combobox').selectOption('unknown_end')
    const g=await root.evaluate(e=>({viewport:innerWidth,page:document.documentElement.scrollWidth,client:e.clientWidth,scroll:e.scrollWidth}))
    assert(g.page<=g.viewport&&g.scroll<=g.client,'unchanged narrow bounds')
    await root.locator('.rr-chart').evaluate(e=>scrollTo({top:scrollY+e.getBoundingClientRect().top-110,behavior:'instant'}))
    path='output/playwright/records1706-formal/aria-v2-unknown-mobile.png';await page.screenshot({path,animations:'disabled'});shots.push(path)
    checks.push({geometry:g})
    await page.setViewportSize({width:1440,height:1000})
    return {passed:true,scope:'targeted final-production description/marker/value and narrow-layout verification after isolated SVG-desc repair',checks,shots,diagnostics:page.researchQA}
  }catch(e){return {passed:false,error:String(e),checks,shots,diagnostics:page.researchQA}}
}
