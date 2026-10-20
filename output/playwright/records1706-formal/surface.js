async page => {
  const checks=[],shots=[],assert=(v,m)=>{if(!v)throw Error(m)},w=m=>page.locator('[data-record-mode="'+m+'"]')
  const capture=async(name,target)=>{await target.evaluate(e=>scrollTo({top:scrollY+e.getBoundingClientRect().top-110,behavior:'instant'}));const path='output/playwright/records1706-formal/'+name+'.png';await page.screenshot({path,animations:'disabled'});shots.push(path)}
  const geometry=async root=>await root.evaluate(e=>({mode:e.dataset.recordMode,viewport:innerWidth,pageWidth:document.documentElement.scrollWidth,client:e.clientWidth,scroll:e.scrollWidth,right:e.getBoundingClientRect().right,controls:[...e.querySelectorAll('select,button')].map(x=>({height:x.getBoundingClientRect().height,right:x.getBoundingClientRect().right}))}))
  try{
    await page.setViewportSize({width:390,height:844})
    await page.waitForFunction(()=>document.querySelector('.VPSidebar').getBoundingClientRect().right<=1)
    for(const mode of ['resources','integrity']){
      const root=w(mode),g=await geometry(root)
      assert(g.pageWidth<=g.viewport&&g.scroll<=g.client+1&&g.right<=g.viewport&&g.controls.every(x=>x.height>=43&&x.right<=g.right+1),'390 containment '+mode)
      checks.push(g);await capture('mobile390-'+mode,root)
    }
    await w('integrity').locator('.rr-file summary').click()
    await capture('mobile390-file-identities',w('integrity').locator('.rr-file'))
    await w('integrity').locator('.rr-file summary').click()
    await w('resources').locator('.rr-record summary').click()
    const pre=w('resources').locator('.rr-record pre');await pre.focus();await pre.press('ArrowRight')
    await page.waitForFunction(()=>document.querySelector('.rr-record[open] pre').scrollLeft>0)
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'record contained')
    checks.push({recordKeyboardScroll:true});await w('resources').locator('.rr-record summary').click()
    await page.setViewportSize({width:1440,height:1000});await page.getByRole('switch',{name:'切换为深色',exact:true}).click()
    await page.setViewportSize({width:320,height:900});await page.waitForFunction(()=>document.querySelector('.VPSidebar').getBoundingClientRect().right<=1)
    for(const state of ['unchanged','changed_file','changed_file_and_manifest'])for(const basis of ['internal_only','prior_anchor']){
      await w('integrity').getByRole('combobox',{name:'包的状态',exact:true}).selectOption(state)
      await w('integrity').getByRole('combobox',{name:'依据哪份清单身份',exact:true}).selectOption(basis)
      const g=await geometry(w('integrity'));assert(g.scroll<=g.client+1&&g.pageWidth<=g.viewport,'320 integrity content contained')
      checks.push({state,basis,geometry:g})
    }
    await capture('mobile320-dark-refusal',w('integrity').locator('.rr-verdict'))
    await capture('mobile320-dark-manifest-identities',w('integrity').locator(':scope > .rr-identities'))
    for(const id of ['unknown_end','authored_confirmed_end_170']){
      await w('resources').getByRole('combobox').selectOption(id)
      const g=await geometry(w('resources'));assert(g.scroll<=g.client+1&&g.pageWidth<=g.viewport,'320 resource content contained')
      checks.push({id,geometry:g})
    }
    await capture('mobile320-dark-resource-totals',w('resources').locator('.rr-devices'))
    await w('resources').getByRole('combobox').selectOption('unknown_end')
    const chart=w('resources').locator('.rr-chart')
    await chart.focus();for(let i=0;i<22;i++)await chart.press('ArrowRight')
    await page.waitForFunction(()=>{const e=document.querySelector('.rr-chart');return e.scrollLeft>=e.scrollWidth-e.clientWidth-2})
    const chartEnd=await chart.evaluate(e=>({left:e.scrollLeft,client:e.clientWidth,scroll:e.scrollWidth,focus:e.matches(':focus-visible'),overflow:getComputedStyle(e).overflowX}))
    assert(chartEnd.left>0&&chartEnd.focus&&chartEnd.overflow==='auto','chart keyboard end')
    checks.push({chartEnd});await capture('mobile320-dark-timeline-end',chart)
    const table=w('resources').getByRole('region',{name:'作者资源明细，窄屏可横向滚动',exact:true})
    await table.focus();for(let i=0;i<28;i++)await table.press('ArrowRight')
    await page.waitForFunction(()=>{const e=document.querySelector('[aria-label="作者资源明细，窄屏可横向滚动"]');return e.scrollLeft>=e.scrollWidth-e.clientWidth-2})
    const end=await table.evaluate(e=>({left:e.scrollLeft,right:e.getBoundingClientRect().right,last:e.querySelector('tr:last-child td:last-child').getBoundingClientRect().right,focus:e.matches(':focus-visible')}))
    assert(end.last<=end.right+1&&end.focus,'last evidence column visible');checks.push({tableEnd:end});await capture('mobile320-table-end',table)
    const contrast=await page.evaluate(()=>{
      const lum=s=>{const c=s.match(/[\d.]+/g).slice(0,3).map(Number).map(x=>{x/=255;return x<=.04045?x/12.92:((x+.055)/1.055)**2.4});return .2126*c[0]+.7152*c[1]+.0722*c[2]}
      const pairs=[...document.querySelectorAll('.rr-devices dd')].map(e=>[e,e.parentElement])
      const verdict=document.querySelector('.rr-verdict strong');pairs.push([verdict,verdict.parentElement])
      return pairs.map(([e,bg])=>{const a=lum(getComputedStyle(e).color),b=lum(getComputedStyle(bg).backgroundColor);return (Math.max(a,b)+.05)/(Math.min(a,b)+.05)})
    });assert(contrast.every(x=>x>=4.5),'dark result contrast');checks.push({contrast})
    const formulas=await page.locator('.katex-display').evaluateAll(es=>es.map((e,i)=>({i,visible:!!e.getClientRects().length,client:e.clientWidth,scroll:e.scrollWidth,tabindex:e.getAttribute('tabindex')})))
    const target=formulas.find(x=>x.visible&&x.scroll>x.client+20);assert(target,'wide formula observed')
    const formula=page.locator('.katex-display').nth(target.i);await formula.focus();await formula.press('ArrowRight')
    await page.waitForFunction(i=>document.querySelectorAll('.katex-display')[i].scrollLeft>0,target.i)
    checks.push({formula:target,keyboard:await formula.evaluate(e=>({left:e.scrollLeft,focus:e.matches(':focus-visible')}))});await capture('mobile320-formula-scroll',formula)
    await page.setViewportSize({width:1440,height:1000});await page.getByRole('switch',{name:'切换为浅色',exact:true}).click()
    for(const mode of ['resources','integrity'])await w(mode).getByRole('button',{name:'复位本例',exact:true}).click()
    await page.evaluate(()=>scrollTo({top:0,behavior:'instant'}))
    return {passed:true,checks,shots,diagnostics:page.researchQA,scope:'surface assertions; final diagnostics checked separately'}
  }catch(e){return {passed:false,error:String(e),checks,shots,diagnostics:page.researchQA}}
}
