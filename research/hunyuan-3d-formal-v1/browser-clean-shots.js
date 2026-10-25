async page => {
 const base='http://127.0.0.1:4214/llm-from-zero/zh-cn/',shots=[];
 for(const [slug,width,dark,mode] of [['labs/star-surface',1280,false,'render'],['labs/star-surface',390,true,'star'],['papers/hunyuan3d25',1280,false,'material'],['papers/hunyuan3d21',390,true,'material']]){
  await page.goto(base+slug);await page.locator('.reading-toolbar').waitFor();await page.setViewportSize({width,height:4000});
  await page.getByRole('button',{name:'阅读设置',exact:true}).click();await page.getByRole('button',{name:'恢复默认',exact:true}).click();await page.keyboard.press('Escape');await page.evaluate(v=>document.documentElement.classList.toggle('dark',v),dark);
  const root=page.locator(mode==='material'?'[data-shared-material]':'[data-surface-evidence]');await root.waitFor();
  if(mode!=='material'){
   await root.locator('[data-control="asset-mode"]').selectOption(mode);await page.waitForFunction(()=>{const a=[...document.querySelectorAll('[data-surface-evidence] .asset-pictures img')];return a.length===2&&a.every(x=>x.complete&&x.naturalWidth===64&&!x.classList.contains('pending'))});
  }
  // Only for long element captures: suppress fixed navigation overlays, not content.
  const style=await page.addStyleTag({content:'html,*{scroll-behavior:auto!important}.VPNav,.VPLocalNav,.reading-progress{visibility:hidden!important}'});
  await root.evaluate(e=>window.scrollTo(0,Math.max(0,e.getBoundingClientRect().top+scrollY-20)));await page.waitForTimeout(100);
  const file=`output/playwright/hunyuan-3d-formal/clean-${slug.replace('/','-')}-${width}.png`;await root.screenshot({path:file,animations:'disabled'});shots.push({file,slug,width,dark,mode,fixed_navigation_hidden_for_element_capture_only:true});await style.evaluate(e=>e.remove());
 }
 return {passed:true,screenshots:shots};
}
