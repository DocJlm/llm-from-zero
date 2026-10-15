async (page) => {
  await page.setViewportSize({width:390,height:1800});
  const states = () => page.evaluate(() => [...document.querySelectorAll('.VPNavScreen,.VPBackdrop,.VPSidebar,.reading-preferences,.viewer-container')].map(el => ({
    tag:el.tagName,className:el.className,display:getComputedStyle(el).display,visibility:getComputedStyle(el).visibility,
    opacity:getComputedStyle(el).opacity,rect:{x:el.getBoundingClientRect().x,y:el.getBoundingClientRect().y,width:el.getBoundingClientRect().width,height:el.getBoundingClientRect().height},
    text:el.textContent.slice(0,70)
  })));
  const before=await states();
  await page.evaluate(async()=>{await Promise.allSettled(document.getAnimations().filter(a=>a.effect?.getComputedTiming().iterations!==Infinity).map(a=>a.finished))});
  const after=await states();
  await page.locator('.resolution-lab[data-mode="images"]').screenshot({path:'output/playwright/resolution-v1/images-mobile-settled-v2.png'});
  return {before,after};
}
