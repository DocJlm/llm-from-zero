async page=>{
 const checks=[],shots=[],assert=(ok,m)=>{if(!ok)throw Error(m)},w=m=>page.locator('[data-diffusion-mode="'+m+'"]');
 const capture=async(m,label)=>{const path='output/playwright/diffusion1612/'+label+'-'+m+'.png';await w(m).screenshot({path,animations:'disabled',style:'.VPNav,.VPLocalNav{visibility:hidden!important}'});shots.push(path)};
 try{
  await page.setViewportSize({width:390,height:844});await page.waitForTimeout(250);
  await w('unet').getByRole('button',{name:/上行4/}).click();await w('unet').getByRole('button',{name:'恢复本例',exact:true}).click();
  assert(await w('unet').locator('.stages').evaluate(e=>e.parentElement.scrollLeft)===0,'UNet reset scroll');checks.push('UNet reset scroll');
  const decoderText=await w('decoder').locator('.equation').textContent();assert(decoderText.includes('区间：0 →'),'negative zero normalized');checks.push('display zero');
  await w('forward').evaluate(e=>scrollTo(0,scrollY+e.getBoundingClientRect().top-70));await page.waitForTimeout(150);
  await page.screenshot({path:'output/playwright/diffusion1612/mobile-viewport-top.png'});shots.push('output/playwright/diffusion1612/mobile-viewport-top.png');
  const bounds=await page.evaluate(()=>({width:innerWidth,root:document.documentElement.scrollWidth,items:[...document.querySelectorAll('[data-diffusion-mode]')].map(e=>{const r=e.getBoundingClientRect();return {mode:e.dataset.diffusionMode,left:r.left,right:r.right,scroll:e.scrollWidth,client:e.clientWidth}})}));
  assert(bounds.root<=390&&bounds.items.every(e=>e.left>=0&&e.right<=390&&e.scroll===e.client),'mobile actual bounds');checks.push(bounds);
  // Tall isolated captures avoid Chromium enlarging the viewport midway through an element screenshot.
  await page.setViewportSize({width:390,height:2400});await page.waitForTimeout(250);await capture('forward','stable-mobile');
  await page.setViewportSize({width:1440,height:2000});await page.waitForTimeout(250);await page.getByRole('switch').click();await page.waitForTimeout(250);
  const warm=await w('posterior').evaluate(e=>getComputedStyle(e).getPropertyValue('--warm').trim());assert(warm==='#e4b377','scoped dark accent');checks.push({darkAccent:warm});
  await capture('posterior','stable-dark-desktop');await capture('resources','stable-dark-desktop');
  await page.setViewportSize({width:390,height:2400});await page.waitForTimeout(250);await capture('decoder','stable-dark-mobile');await capture('unet','stable-dark-mobile');
  await page.setViewportSize({width:1440,height:1000});await page.getByRole('switch').click();
  return {passed:true,checks,screenshots:shots,diagnostics:page.diffusionQA};
 }catch(error){return {passed:false,error:String(error),checks,screenshots:shots,diagnostics:page.diffusionQA}}
}
