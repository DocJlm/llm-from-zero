async page => {
  const checks=[],shots=[],assert=(v,m)=>{if(!v)throw Error(m)},w=m=>page.locator('[data-failure-mode="'+m+'"]')
  const capture=async(name,target)=>{await target.evaluate(e=>scrollTo({top:scrollY+e.getBoundingClientRect().top-110,behavior:'instant'}));const path='output/playwright/failure1705-formal/'+name+'.png';await page.screenshot({path,animations:'disabled'});shots.push(path)}
  const geometry=async root=>await root.evaluate(e=>({mode:e.dataset.failureMode,viewport:innerWidth,pageWidth:document.documentElement.scrollWidth,client:e.clientWidth,scroll:e.scrollWidth,right:e.getBoundingClientRect().right,controls:[...e.querySelectorAll('select,button')].map(x=>({height:x.getBoundingClientRect().height,right:x.getBoundingClientRect().right}))}))
  try{
    await page.setViewportSize({width:390,height:844})
    await page.waitForFunction(()=>document.querySelector('.VPSidebar').getBoundingClientRect().right<=1)
    for(const mode of ['archive','intervals']){
      const root=w(mode),g=await geometry(root)
      assert(g.pageWidth<=g.viewport&&g.scroll<=g.client+1&&g.right<=g.viewport&&g.controls.every(x=>x.height>=43&&x.right<=g.right+1),'390 containment '+mode)
      checks.push(g);await capture('mobile390-'+mode,root)
    }
    await w('intervals').locator('.fe-record summary').click()
    const pre=w('intervals').locator('.fe-record pre');await pre.focus();await pre.press('ArrowRight')
    await page.waitForFunction(()=>document.querySelector('.fe-record[open] pre').scrollLeft>0)
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'record contained')
    checks.push({recordKeyboardScroll:true});await w('intervals').locator('.fe-record summary').click()
    await page.setViewportSize({width:1440,height:1000});await page.getByRole('switch',{name:'切换为深色',exact:true}).click()
    await page.setViewportSize({width:320,height:900});await page.waitForFunction(()=>document.querySelector('.VPSidebar').getBoundingClientRect().right<=1)
    for(const id of ['saved_check_path','fixture_identity_blind','zero_increment_control']){
      await w('archive').getByRole('combobox').selectOption(id)
      await w('archive').locator('.fe-identities summary').click()
      const g=await geometry(w('archive'));assert(g.scroll<=g.client+1&&g.pageWidth<=g.viewport,'320 archive identities contained')
      checks.push({id,geometry:g})
      if(id==='fixture_identity_blind')await capture('mobile320-dark-identities',w('archive').locator('.fe-identities'))
      await w('archive').locator('.fe-identities summary').click()
    }
    for(const id of ['wide_near_zero','precise_near_zero','small_positive_precise','large_positive_precise','negative_precise']){
      await w('intervals').getByRole('combobox').selectOption(id)
      const g=await geometry(w('intervals'));assert(g.scroll<=g.client+1&&g.pageWidth<=g.viewport,'320 intervals contained')
      checks.push({id,geometry:g})
    }
    await capture('mobile320-dark-decisions',w('intervals').locator('.fe-decisions'))
    const chart=w('intervals').locator('.fe-chart-scroll')
    await chart.focus();for(let i=0;i<16;i++)await chart.press('ArrowRight')
    const chartEnd=await chart.evaluate(e=>({left:e.scrollLeft,client:e.clientWidth,scroll:e.scrollWidth,focus:e.matches(':focus-visible'),overflow:getComputedStyle(e).overflowX}))
    assert(chartEnd.left>0&&chartEnd.scroll>chartEnd.client&&chartEnd.focus&&chartEnd.overflow==='auto','chart keyboard scroll')
    checks.push({chartEnd});await capture('mobile320-dark-chart-end',chart)
    const table=w('archive').getByRole('region',{name:'四条历史对照记录，窄屏可横向滚动',exact:true})
    await table.focus();for(let i=0;i<28;i++)await table.press('ArrowRight')
    await page.waitForFunction(()=>{const e=document.querySelector('[data-failure-mode="archive"] .fe-scroll');return e.scrollLeft>=e.scrollWidth-e.clientWidth-2})
    const end=await table.evaluate(e=>({left:e.scrollLeft,right:e.getBoundingClientRect().right,last:e.querySelector('tr:last-child td:last-child').getBoundingClientRect().right,focus:e.matches(':focus-visible')}))
    assert(end.last<=end.right+1&&end.focus,'last error value visible with focus');checks.push({tableEnd:end});await capture('mobile320-table-end',table)
    const contrast=await page.evaluate(()=>{
      const lum=s=>{const c=s.match(/[\d.]+/g).slice(0,3).map(Number).map(x=>{x/=255;return x<=.04045?x/12.92:((x+.055)/1.055)**2.4});return .2126*c[0]+.7152*c[1]+.0722*c[2]}
      return [...document.querySelectorAll('.fe-decisions strong')].map(e=>{const a=lum(getComputedStyle(e).color),b=lum(getComputedStyle(e.closest('article')).backgroundColor);return (Math.max(a,b)+.05)/(Math.min(a,b)+.05)})
    });assert(contrast.every(x=>x>=4.5),'dark result contrast');checks.push({contrast})
    const formulas=await page.locator('.katex-display').evaluateAll(es=>es.map((e,i)=>({i,visible:!!e.getClientRects().length,client:e.clientWidth,scroll:e.scrollWidth,tabindex:e.getAttribute('tabindex')})))
    const target=formulas.find(x=>x.visible&&x.scroll>x.client+20);assert(target,'wide formula observed')
    const formula=page.locator('.katex-display').nth(target.i);await formula.focus();await formula.press('ArrowRight')
    await page.waitForFunction(i=>document.querySelectorAll('.katex-display')[i].scrollLeft>0,target.i)
    checks.push({formula:target,keyboard:await formula.evaluate(e=>({left:e.scrollLeft,focus:e.matches(':focus-visible')}))});await capture('mobile320-formula-scroll',formula)
    await page.setViewportSize({width:1440,height:1000});await page.getByRole('switch',{name:'切换为浅色',exact:true}).click()
    for(const mode of ['archive','intervals'])await w(mode).getByRole('button',{name:'复位本例',exact:true}).click()
    await page.evaluate(()=>scrollTo({top:0,behavior:'instant'}))
    return {passed:true,checks,shots,diagnostics:page.researchQA,scope:'surface assertions; final diagnostics checked separately'}
  }catch(e){return {passed:false,error:String(e),checks,shots,diagnostics:page.researchQA}}
}
