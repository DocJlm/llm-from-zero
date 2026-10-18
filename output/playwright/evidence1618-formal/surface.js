async page => {
  const checks=[],shots=[],assert=(v,m)=>{if(!v)throw Error(m)};
  const capture=async name=>{const path='output/playwright/evidence1618-formal/'+name+'.png';await page.screenshot({path});shots.push(path)};
  try{
    await page.setViewportSize({width:1440,height:1000});const banner=await page.getByRole('banner').ariaSnapshot();assert(banner.includes('切换为深色'),'theme control observed');
    await page.setViewportSize({width:390,height:844});await page.waitForFunction(()=>document.querySelector('.VPSidebar').getBoundingClientRect().right<=1,{},{timeout:10000});
    for(const mode of ['geometry','clock','citation','receipt','version','denominator']){
      const root=page.locator('.en-lab[data-mode="'+mode+'"]');await root.evaluate(e=>scrollTo({top:scrollY+e.getBoundingClientRect().top-115,behavior:'instant'}));
      const metrics=await root.evaluate(e=>({mode:e.dataset.mode,viewport:innerWidth,pageWidth:document.documentElement.scrollWidth,client:e.clientWidth,scroll:e.scrollWidth,right:e.getBoundingClientRect().right,controls:[...e.querySelectorAll('button,input,select')].filter(x=>x.getClientRects().length).map(x=>({width:x.getBoundingClientRect().width,height:x.getBoundingClientRect().height}))}));
      assert(metrics.pageWidth<=metrics.viewport&&metrics.right<=metrics.viewport&&metrics.scroll<=metrics.client+2,'local widget overflow '+mode);assert(metrics.controls.every(x=>x.height>=43),'touch height '+mode);checks.push(metrics);
      if(mode==='geometry')await capture('mobile390-geometry');
    }
    await page.setViewportSize({width:1440,height:1000});await page.getByRole('switch',{name:'切换为深色',exact:true}).click();await page.waitForFunction(()=>document.documentElement.classList.contains('dark'));
    await page.setViewportSize({width:320,height:900});await page.waitForFunction(()=>document.querySelector('.VPSidebar').getBoundingClientRect().right<=1,{},{timeout:10000});
    const c=page.locator('.en-lab[data-mode="citation"]');await c.evaluate(e=>scrollTo({top:scrollY+e.getBoundingClientRect().top-115,behavior:'instant'}));
    const dark=await c.evaluate(e=>{const lum=s=>{const c=s.match(/[\d.]+/g).slice(0,3).map(Number).map(x=>{x/=255;return x<=.04045?x/12.92:((x+.055)/1.055)**2.4});return .2126*c[0]+.7152*c[1]+.0722*c[2]};const contrast=x=>{const s=getComputedStyle(x),a=lum(s.color),b=lum(s.backgroundColor);return (Math.max(a,b)+.05)/(Math.min(a,b)+.05)};return {pageWidth:document.documentElement.scrollWidth,viewport:innerWidth,chosen:contrast(e.querySelector('td.chosen')),button:contrast(e.querySelector('button'))}});
    assert(dark.pageWidth<=dark.viewport&&dark.chosen>=4.5&&dark.button>=4.5,'dark contrast and overflow');checks.push({dark});await capture('mobile320-dark-citation');
    const formulae=await page.locator('.vp-doc .katex-display').evaluateAll(es=>es.map((e,i)=>({i,visible:!!e.getClientRects().length,client:e.clientWidth,scroll:e.scrollWidth,tabindex:e.getAttribute('tabindex'),overflow:getComputedStyle(e).overflowX})));
    const target=formulae.find(x=>x.visible&&x.scroll>x.client+20);assert(target,'long formula observed');const f=page.locator('.vp-doc .katex-display').nth(target.i);await f.evaluate(e=>scrollTo({top:scrollY+e.getBoundingClientRect().top-200,behavior:'instant'}));await f.focus();await f.press('ArrowRight');await page.waitForFunction(i=>document.querySelectorAll('.vp-doc .katex-display')[i].scrollLeft>0,target.i,{timeout:5000});checks.push({formula:target,keyboardScroll:await f.evaluate(e=>({scrollLeft:e.scrollLeft,visibleFocus:e.matches(':focus-visible')}))});await capture('mobile320-formula');
    await page.setViewportSize({width:1440,height:1000});await page.getByRole('switch',{name:'切换为浅色',exact:true}).click();await page.evaluate(()=>scrollTo({top:0,behavior:'instant'}));
    return {passed:Object.values(page.evidenceQA).every(a=>!a.length),checks,shots,diagnostics:page.evidenceQA};
  }catch(e){return {passed:false,error:String(e),checks,shots,diagnostics:page.evidenceQA}}
}
