async page => {
  const checks=[],shots=[],assert=(v,m)=>{if(!v)throw Error(m)},w=mode=>page.locator('.rt-lab[data-replication-mode="'+mode+'"]')
  const capture=async(name,target)=>{await target.evaluate(e=>scrollTo({top:scrollY+e.getBoundingClientRect().top-110,behavior:'instant'}));await page.waitForFunction(()=>document.getAnimations().every(a=>a.playState!=='running'),{},{timeout:10000});const path='output/playwright/replication1703-formal/'+name+'.png';await page.screenshot({path});shots.push(path)}
  try{
    await page.setViewportSize({width:390,height:844});await page.waitForFunction(()=>document.querySelector('.VPSidebar').getBoundingClientRect().right<=1)
    for(const mode of ['sensitivity','trace']){
      const root=w(mode);const geometry=await root.evaluate(e=>({mode:e.dataset.replicationMode,viewport:innerWidth,width:document.documentElement.scrollWidth,client:e.clientWidth,scroll:e.scrollWidth,right:e.getBoundingClientRect().right,controls:[...e.querySelectorAll('select,button')].map(x=>({height:x.getBoundingClientRect().height,width:x.getBoundingClientRect().width}))}))
      assert(geometry.width<=geometry.viewport&&geometry.scroll<=geometry.client+2&&geometry.right<=geometry.viewport,'overflow '+mode);assert(geometry.controls.every(x=>x.height>=43),'control heights')
      checks.push(geometry);await capture('mobile390-'+mode,root)
    }
    await capture('mobile390-trace-values',w('trace').locator('.rt-current'))
    const table=w('sensitivity').getByRole('region',{name:'六坐标对照，窄屏可横向滚动',exact:true})
    const before=await table.evaluate(e=>({client:e.clientWidth,scroll:e.scrollWidth,tabindex:e.getAttribute('tabindex'),overflow:getComputedStyle(e).overflowX}))
    assert(before.scroll>before.client&&before.tabindex==='0'&&before.overflow==='auto','comparison table scroll')
    await table.focus();for(let i=0;i<24;i++)await table.press('ArrowRight')
    await page.waitForFunction(()=>{const e=document.querySelector('.rt-scroll');return e.scrollLeft>=e.scrollWidth-e.clientWidth-2})
    checks.push({table:before,atEnd:await table.evaluate(e=>({left:e.scrollLeft,visibleFocus:e.matches(':focus-visible')}))});await capture('mobile390-table-end',table)
    await w('trace').getByText('查看完整数值、条件和来源身份',{exact:true}).click()
    const pre=w('trace').locator('.rt-record pre');await pre.focus();await pre.press('ArrowRight');await page.waitForFunction(()=>document.querySelector('.rt-record[open] pre').scrollLeft>0)
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'record local overflow');checks.push({recordKeyboardScroll:true});await w('trace').getByText('查看完整数值、条件和来源身份',{exact:true}).click()
    await page.setViewportSize({width:1440,height:1000});await page.getByRole('switch',{name:'切换为深色',exact:true}).click();await page.setViewportSize({width:320,height:900})
    await page.waitForFunction(()=>document.querySelector('.VPSidebar').getBoundingClientRect().right<=1)
    await w('trace').getByRole('combobox',{name:'数值精度',exact:true}).selectOption('float32')
    await capture('mobile320-dark-sensitivity',w('sensitivity'))
    await capture('mobile320-dark-trace',w('trace').locator('.rt-current'))
    const contrast=await page.evaluate(()=>{
      const lum=s=>{const c=s.match(/[\d.]+/g).slice(0,3).map(Number).map(x=>{x/=255;return x<=.04045?x/12.92:((x+.055)/1.055)**2.4});return .2126*c[0]+.7152*c[1]+.0722*c[2]}
      const ratio=(x,bg)=>{const a=lum(getComputedStyle(x).color),b=lum(getComputedStyle(bg).backgroundColor);return(Math.max(a,b)+.05)/(Math.min(a,b)+.05)}
      const s=document.querySelector('[data-replication-mode="sensitivity"]'),t=document.querySelector('[data-replication-mode="trace"]')
      return {viewport:innerWidth,width:document.documentElement.scrollWidth,caution:ratio(s.querySelector('.rt-verdict strong'),s.querySelector('.rt-verdict')),current:ratio(t.querySelector('.rt-current>strong'),t.querySelector('.rt-current')),button:ratio(t.querySelector('footer button'),t.querySelector('footer button'))}
    });assert(contrast.width<=contrast.viewport&&contrast.caution>=4.5&&contrast.current>=4.5&&contrast.button>=4.5,'dark contrast');checks.push({contrast})
    const formulae=await page.locator('.katex-display').evaluateAll(es=>es.map((e,i)=>({i,visible:!!e.getClientRects().length,client:e.clientWidth,scroll:e.scrollWidth,tabindex:e.getAttribute('tabindex')})))
    const target=formulae.find(x=>x.visible&&x.scroll>x.client+20);assert(target,'wide formula observed')
    const f=page.locator('.katex-display').nth(target.i);await f.focus();await f.press('ArrowRight');await page.waitForFunction(i=>document.querySelectorAll('.katex-display')[i].scrollLeft>0,target.i)
    checks.push({formula:target,keyboard:await f.evaluate(e=>({left:e.scrollLeft,focus:e.matches(':focus-visible')}))});await capture('mobile320-formula-scroll',f)
    await page.setViewportSize({width:1440,height:1000});await page.getByRole('switch',{name:'切换为浅色',exact:true}).click()
    for(const mode of ['sensitivity','trace'])await w(mode).getByRole('button',{name:'复位本例',exact:true}).click()
    await page.evaluate(()=>scrollTo({top:0,behavior:'instant'}))
    return {passed:Object.values(page.researchQA).every(a=>!a.length),checks,shots,diagnostics:page.researchQA}
  }catch(e){return {passed:false,error:String(e),checks,shots,diagnostics:page.researchQA}}
}
