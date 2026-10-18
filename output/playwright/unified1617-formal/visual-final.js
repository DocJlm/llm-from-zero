async page => {
  const checks=[],shots=[],assert=(v,m)=>{if(!v)throw Error(m)}
  const capture=async name=>{const path='output/playwright/unified1617-formal/'+name+'.png';await page.screenshot({path});shots.push(path)}
  async function layout(width,dark){
    await page.setViewportSize({width:1440,height:1000})
    if(await page.locator('html').evaluate(e=>e.classList.contains('dark'))!==dark)await page.getByRole('switch',{name:dark?'切换为深色':'切换为浅色',exact:true}).click()
    await page.setViewportSize({width,height:1000})
    await page.waitForFunction(()=>document.querySelector('.VPSidebar').getBoundingClientRect().right<=1,{},{timeout:10000})
    await page.evaluate(()=>document.fonts.ready)
  }
  try{
    for(const [width,dark,mode] of [[390,false,'representation'],[320,true,'attention']]){
      await layout(width,dark)
      const root=page.locator('[data-unified-mode="'+mode+'"]')
      await root.evaluate(e=>scrollTo({top:scrollY+e.getBoundingClientRect().top-110,behavior:'instant'}))
      const geometry=await page.evaluate(()=>({viewport:innerWidth,width:document.documentElement.scrollWidth,sidebarRight:document.querySelector('.VPSidebar').getBoundingClientRect().right}))
      assert(geometry.width===width&&geometry.sidebarRight<=1,'stable viewport geometry');checks.push({mode,dark,geometry})
      await capture('mobile'+width+'-'+mode+'-stable')
    }
    const last=page.getByText('展开完整解答',{exact:true}).last();await last.click()
    const formulae=await page.locator('.vp-doc .katex-display').evaluateAll(es=>es.map((e,i)=>({i,visible:!!e.getClientRects().length,client:e.clientWidth,scroll:e.scrollWidth,tabindex:e.getAttribute('tabindex'),role:e.getAttribute('role'),overflow:getComputedStyle(e).overflowX})))
    checks.push({formulae})
    const target=formulae.find(e=>e.visible&&e.scroll>e.client+20)
    assert(target,'observed overflowing formula')
    const f=page.locator('.vp-doc .katex-display').nth(target.i)
    await f.evaluate(e=>scrollTo({top:scrollY+e.getBoundingClientRect().top-200,behavior:'instant'}))
    await f.focus();await f.press('ArrowRight')
    await page.waitForFunction(i=>document.querySelectorAll('.vp-doc .katex-display')[i].scrollLeft>0,target.i,{timeout:5000})
    checks.push({formulaKeyboardScroll:await f.evaluate(e=>({scrollLeft:e.scrollLeft,focus:e.matches(':focus-visible')}))})
    await capture('mobile320-formula-keyboard')
    await last.click()
    await page.setViewportSize({width:1440,height:1000})
    await page.getByRole('switch',{name:'切换为浅色',exact:true}).click()
    await page.evaluate(()=>scrollTo({top:0,behavior:'instant'}))
    assert(Object.values(page.unifiedFormalQA).every(a=>!a.length),'diagnostics')
    return {passed:true,checks,shots,diagnostics:page.unifiedFormalQA}
  }catch(e){return {passed:false,error:String(e),checks,shots,diagnostics:page.unifiedFormalQA}}
}
