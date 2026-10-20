async page => {
  const checks=[],shots=[],assert=(v,m)=>{if(!v)throw Error(m)},w=mode=>page.locator('[data-comparison-mode="'+mode+'"]')
  const capture=async(name,target)=>{await target.evaluate(e=>scrollTo({top:scrollY+e.getBoundingClientRect().top-110,behavior:'instant'}));await page.waitForFunction(()=>document.getAnimations().every(a=>a.playState!=='running'),{},{timeout:10000});const path='output/playwright/comparisons1704-formal/'+name+'.png';await page.screenshot({path});shots.push(path)}
  const geometry=async root=>await root.evaluate(e=>({mode:e.dataset.comparisonMode,viewport:innerWidth,pageWidth:document.documentElement.scrollWidth,client:e.clientWidth,scroll:e.scrollWidth,right:e.getBoundingClientRect().right,controls:[...e.querySelectorAll('select,button')].map(x=>({height:x.getBoundingClientRect().height,right:x.getBoundingClientRect().right}))}))
  try{
    await page.setViewportSize({width:390,height:844})
    await page.waitForFunction(()=>document.querySelector('.VPSidebar').getBoundingClientRect().right<=1)
    for(const mode of ['factorial','rng']){
      const root=w(mode),g=await geometry(root)
      assert(g.pageWidth<=g.viewport&&g.scroll<=g.client+1&&g.right<=g.viewport&&g.controls.every(x=>x.height>=43&&x.right<=g.right+1),'390 containment '+mode)
      checks.push(g);await capture('mobile390-'+mode,root)
    }
    await capture('mobile390-rng-values',w('rng').locator('.cc-stream').first())
    await w('rng').getByText('查看完整结果与来源身份',{exact:true}).click()
    const pre=w('rng').locator('.cc-record pre');await pre.focus();await pre.press('ArrowRight')
    await page.waitForFunction(()=>document.querySelector('.cc-record[open] pre').scrollLeft>0)
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'record contained')
    checks.push({recordKeyboardScroll:true});await w('rng').getByText('查看完整结果与来源身份',{exact:true}).click()
    await page.setViewportSize({width:1440,height:1000});await page.getByRole('switch',{name:'切换为深色',exact:true}).click()
    await page.setViewportSize({width:320,height:900});await page.waitForFunction(()=>document.querySelector('.VPSidebar').getBoundingClientRect().right<=1)
    for(const weighting of ['question','parent'])for(const factor of ['a','b']){
      await w('factorial').getByRole('combobox',{name:'题表怎样加权',exact:true}).selectOption(weighting)
      await w('factorial').getByRole('combobox',{name:'观察哪项改动',exact:true}).selectOption(factor)
      const g=await geometry(w('factorial'));assert(g.scroll<=g.client+1&&g.pageWidth<=g.viewport,'320 factorial internal bounds')
      checks.push({weighting,factor,geometry:g})
    }
    await capture('mobile320-dark-factorial',w('factorial'))
    for(const organization of ['shared','separate'])for(const draws of ['2','3']){
      await w('rng').getByRole('combobox',{name:'随机状态怎样组织',exact:true}).selectOption(organization)
      await w('rng').getByRole('combobox',{name:'前段取数次数',exact:true}).selectOption(draws)
      const g=await geometry(w('rng'));assert(g.scroll<=g.client+1&&g.pageWidth<=g.viewport,'320 rng internal bounds')
      const values=await w('rng').locator('.cc-stream code').evaluateAll(es=>es.map(e=>({left:e.getBoundingClientRect().left,right:e.getBoundingClientRect().right,scroll:e.scrollWidth,client:e.clientWidth,text:e.textContent})))
      assert(values.every(x=>x.left>=0&&x.right<=320),'decimal visible bounds')
      checks.push({organization,draws,geometry:g,values})
    }
    await w('rng').getByRole('combobox',{name:'随机状态怎样组织',exact:true}).selectOption('shared')
    await capture('mobile320-dark-rng',w('rng').locator('.cc-stream').first())
    const table=w('factorial').getByRole('region',{name:'逐题四格与权重，窄屏可横向滚动',exact:true})
    const before=await table.evaluate(e=>({client:e.clientWidth,scroll:e.scrollWidth,tabindex:e.getAttribute('tabindex'),overflow:getComputedStyle(e).overflowX}))
    assert(before.scroll>before.client&&before.tabindex==='0'&&before.overflow==='auto','table accessible scroll')
    await table.focus();for(let i=0;i<28;i++)await table.press('ArrowRight')
    await page.waitForFunction(()=>{const e=document.querySelector('.cc-scroll');return e.scrollLeft>=e.scrollWidth-e.clientWidth-2})
    const end=await table.evaluate(e=>({left:e.scrollLeft,right:e.getBoundingClientRect().right,last:e.querySelector('tr:last-child td:last-child').getBoundingClientRect().right,focus:e.matches(':focus-visible')}))
    assert(end.last<=end.right+1&&end.focus,'last table column visible with focus');checks.push({table:before,end})
    await capture('mobile320-table-end',table)
    const contrast=await page.evaluate(()=>{
      const lum=s=>{const c=s.match(/[\d.]+/g).slice(0,3).map(Number).map(x=>{x/=255;return x<=.04045?x/12.92:((x+.055)/1.055)**2.4});return .2126*c[0]+.7152*c[1]+.0722*c[2]}
      const ratio=(x,bg)=>{const a=lum(getComputedStyle(x).color),b=lum(getComputedStyle(bg).backgroundColor);return(Math.max(a,b)+.05)/(Math.min(a,b)+.05)}
      const f=document.querySelector('[data-comparison-mode="factorial"]'),r=document.querySelector('[data-comparison-mode="rng"]')
      return {interaction:ratio(f.querySelector('.cc-main dd'),f),mean:ratio(f.querySelector('.cc-cell strong'),f.querySelector('.cc-cell')),change:ratio(r.querySelector('.cc-verdict strong'),r.querySelector('.cc-verdict'))}
    });assert(Object.values(contrast).every(x=>x>=4.5),'dark result contrast');checks.push({contrast})
    const formulas=await page.locator('.katex-display').evaluateAll(es=>es.map((e,i)=>({i,visible:!!e.getClientRects().length,client:e.clientWidth,scroll:e.scrollWidth,tabindex:e.getAttribute('tabindex')})))
    const target=formulas.find(x=>x.visible&&x.scroll>x.client+20);assert(target,'wide formula observed')
    const formula=page.locator('.katex-display').nth(target.i);await formula.focus();await formula.press('ArrowRight')
    await page.waitForFunction(i=>document.querySelectorAll('.katex-display')[i].scrollLeft>0,target.i)
    checks.push({formula:target,keyboard:await formula.evaluate(e=>({left:e.scrollLeft,focus:e.matches(':focus-visible')}))});await capture('mobile320-formula-scroll',formula)
    await page.setViewportSize({width:1440,height:1000});await page.getByRole('switch',{name:'切换为浅色',exact:true}).click()
    for(const mode of ['factorial','rng'])await w(mode).getByRole('button',{name:'复位本例',exact:true}).click()
    await page.evaluate(()=>scrollTo({top:0,behavior:'instant'}))
    return {passed:(page.researchQA.errors.length===0&&page.researchQA.failedRequests.length===0&&page.researchQA.badResponses.length===0&&page.researchQA.console.every(m=>m.type==='warning'&&m.text==="The resource http://127.0.0.1:4193/llm-from-zero/assets/inter-roman-latin.Di8DUHzh.woff2 was preloaded using link preload but not used within a few seconds from the window's load event. Please make sure it has an appropriate `as` value and it is preloaded intentionally.")),checks,shots,diagnostics:page.researchQA}
  }catch(e){return {passed:false,error:String(e),checks,shots,diagnostics:page.researchQA}}
}
