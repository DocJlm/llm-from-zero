async page => {
 const modes=['forward','posterior','decoder','unet','sampler','evaluation','resources'],checks=[],screenshots=[];
 const assert=(ok,msg)=>{if(!ok)throw Error(msg)};
 async function shot(m,label){const file='output/playwright/diffusion1612/'+'final-'+label+'-'+m+'.png';await page.locator('[data-diffusion-mode="'+m+'"]').screenshot({path:file,animations:'disabled',style:'.VPNav,.VPLocalNav{visibility:hidden!important}'});screenshots.push(file)}
 try{
  for(const m of modes)await page.locator('[data-diffusion-mode="'+m+'"]').getByRole('button',{name:'恢复本例',exact:true}).click();
  for(const [device,width,height] of [['desktop',1440,1000],['mobile',390,844]]){
   await page.setViewportSize({width,height});
   const audit=await page.evaluate(()=>({width:innerWidth,root:document.documentElement.scrollWidth,widgets:[...document.querySelectorAll('[data-diffusion-mode]')].map(e=>({mode:e.dataset.diffusionMode,width:e.clientWidth,scroll:e.scrollWidth,label:!!document.getElementById(e.getAttribute('aria-labelledby'))})),ids:[...document.querySelectorAll('[id]')].map(e=>e.id)}));
   assert(audit.root<=width,'page overflow '+device);assert(audit.widgets.every(x=>x.width===x.scroll&&x.label),'widget width or label '+device);assert(new Set(audit.ids).size===audit.ids.length,'duplicate ids');checks.push({device,audit});
   for(const m of modes)await shot(m,device);
  }
  const scrolls=page.locator('[data-diffusion-mode] .scroll');
  for(let i=0;i<await scrolls.count();i++){
   const el=scrolls.nth(i);if(!await el.isVisible())continue;
   const needs=await el.evaluate(e=>e.scrollWidth>e.clientWidth+1);if(!needs)continue;
   await el.evaluate(e=>{e.scrollLeft=0});await el.focus();await el.press('ArrowRight');await page.waitForTimeout(180);
   const offset=await el.evaluate(e=>e.scrollLeft);assert(offset>0,'keyboard scrolling '+i);checks.push({scroll:i,offset});
  }
  await page.setViewportSize({width:1440,height:1000});await page.getByRole('switch').click();
  assert(await page.locator('html').evaluate(e=>e.classList.contains('dark')),'dark theme');
  await shot('posterior','dark-desktop');await shot('resources','dark-desktop');
  await page.setViewportSize({width:390,height:844});await shot('decoder','dark-mobile');await shot('unet','dark-mobile');
  const darkWidth=await page.evaluate(()=>document.documentElement.scrollWidth);assert(darkWidth<=390,'dark mobile overflow');checks.push({darkWidth});
  await page.setViewportSize({width:1440,height:1000});await page.getByRole('switch').click();
  return {passed:true,checks,screenshots,diagnostics:page.diffusionQA};
 }catch(error){return {passed:false,error:String(error),checks,screenshots,diagnostics:page.diffusionQA}}
}
