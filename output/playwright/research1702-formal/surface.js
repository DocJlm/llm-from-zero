async page => {
  const checks=[],shots=[],assert=(v,m)=>{if(!v)throw Error(m)},w=mode=>page.locator('.re-lab[data-evidence-mode="'+mode+'"]')
  const capture=async(name,target)=>{await target.evaluate(e=>scrollTo({top:scrollY+e.getBoundingClientRect().top-110,behavior:'instant'}));await page.waitForFunction(()=>document.getAnimations().every(a=>a.playState!=='running'),{},{timeout:10000});const path='output/playwright/research1702-formal/'+name+'.png';await page.screenshot({path});shots.push(path)}
  try{
    await page.setViewportSize({width:390,height:844});await page.waitForFunction(()=>document.querySelector('.VPSidebar').getBoundingClientRect().right<=1)
    for(const mode of ['rates','formula']){
      const root=w(mode);const g=await root.evaluate(e=>({mode:e.dataset.evidenceMode,viewport:innerWidth,width:document.documentElement.scrollWidth,client:e.clientWidth,scroll:e.scrollWidth,right:e.getBoundingClientRect().right,controls:[...e.querySelectorAll('select,button')].map(x=>({width:x.getBoundingClientRect().width,height:x.getBoundingClientRect().height}))}))
      assert(g.width<=g.viewport&&g.right<=g.viewport&&g.scroll<=g.client+2,'overflow '+mode);assert(g.controls.every(x=>x.height>=43),'touch controls');checks.push(g);await capture('mobile390-'+mode,root)
    }
    await capture('mobile390-formula-result',w('formula').locator('.re-comparison'))
    await w('rates').getByText('查看输入、计算和来源身份',{exact:true}).click();const pre=w('rates').locator('.re-record pre');await pre.focus();await pre.press('ArrowRight')
    await page.waitForFunction(()=>document.querySelector('.re-record[open] pre').scrollLeft>0)
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'JSON containment');checks.push({rawKeyboardScroll:true});await w('rates').getByText('查看输入、计算和来源身份',{exact:true}).click()
    await page.setViewportSize({width:1440,height:1000});await page.getByRole('switch',{name:'切换为深色',exact:true}).click();await page.setViewportSize({width:320,height:900});await page.waitForFunction(()=>document.querySelector('.VPSidebar').getBoundingClientRect().right<=1)
    await w('formula').getByRole('combobox',{name:'两组方向的关系',exact:true}).selectOption('orthogonal')
    await capture('mobile320-dark-formula',w('formula').locator('.re-comparison'));await capture('mobile320-dark-rates',w('rates'))
    const contrast=await page.evaluate(()=>{
      const lum=s=>{const c=s.match(/[\d.]+/g).slice(0,3).map(Number).map(x=>{x/=255;return x<=.04045?x/12.92:((x+.055)/1.055)**2.4});return .2126*c[0]+.7152*c[1]+.0722*c[2]}
      const ratio=(x,b)=>{const a=lum(getComputedStyle(x).color),bg=lum(getComputedStyle(b).backgroundColor);return(Math.max(a,bg)+.05)/(Math.min(a,bg)+.05)}
      const root=document.querySelector('.re-lab'),r=root.querySelector('.re-result'),p=document.querySelector('.re-printed')
      return {viewport:innerWidth,width:document.documentElement.scrollWidth,rate:ratio(r.querySelector('strong'),r),printed:ratio(p.querySelector('strong'),p),button:ratio(root.querySelector('button'),root.querySelector('button'))}
    });assert(contrast.width<=contrast.viewport&&contrast.rate>=4.5&&contrast.printed>=4.5&&contrast.button>=4.5,'dark geometry and contrast');checks.push({contrast})
    const formulae=await page.locator('.katex-display').evaluateAll(es=>es.map((e,i)=>({i,visible:!!e.getClientRects().length,client:e.clientWidth,scroll:e.scrollWidth,tabindex:e.getAttribute('tabindex')})))
    const target=formulae.find(x=>x.visible&&x.scroll>x.client+20);assert(target,'wide formula exists')
    const f=page.locator('.katex-display').nth(target.i);await f.focus();await f.press('ArrowRight');await page.waitForFunction(i=>document.querySelectorAll('.katex-display')[i].scrollLeft>0,target.i)
    checks.push({formula:target,keyboard:await f.evaluate(e=>({left:e.scrollLeft,focus:e.matches(':focus-visible')}))});await capture('mobile320-formula-scroll',f)
    const tables=await page.locator('.vp-doc table').evaluateAll(es=>es.map(e=>({text:e.innerText.slice(0,45),client:e.clientWidth,scroll:e.scrollWidth,parent:e.parentElement.className,parentClient:e.parentElement.clientWidth,parentScroll:e.parentElement.scrollWidth})))
    checks.push({tables})
    await page.setViewportSize({width:1440,height:1000});await page.getByRole('switch',{name:'切换为浅色',exact:true}).click()
    for(const mode of ['rates','formula'])await w(mode).getByRole('button',{name:'复位本例',exact:true}).click()
    await page.evaluate(()=>scrollTo({top:0,behavior:'instant'}))
    return {passed:Object.values(page.researchQA).every(a=>!a.length),checks,shots,diagnostics:page.researchQA}
  }catch(e){return {passed:false,error:String(e),checks,shots,diagnostics:page.researchQA}}
}
