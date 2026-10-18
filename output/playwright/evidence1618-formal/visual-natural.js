async page => {
  await page.waitForFunction(()=>document.getAnimations().every(a=>a.playState!=='running'),{},{timeout:10000});
  const state=await page.evaluate(()=>({y:scrollY,navTop:document.querySelector('.VPNav').getBoundingClientRect().top,titleTop:document.querySelector('.vp-doc h1').getBoundingClientRect().top,animations:document.getAnimations().length}));
  await page.screenshot({path:'output/playwright/evidence1618-formal/lab-desktop-natural-v2.png'});
  return {passed:state.y===0&&state.navTop===0&&state.titleTop>100&&state.titleTop<500&&Object.values(page.evidenceFollowup).every(a=>!a.length),state,diagnostics:page.evidenceFollowup};
}
