async page => {
 const shots=[];
 for(const mode of ['timing','resample','channels','windows','mel','codec','masks','trace']){
  const e=page.locator('.audio-input-lab[data-mode="'+mode+'"]');
  await e.evaluate(e=>e.scrollIntoView({block:'start',behavior:'instant'}));await page.evaluate(()=>window.scrollBy(0,-140));await page.waitForTimeout(250);
  const box=await e.boundingBox();
  const path='output/playwright/audio1608/viewport-'+mode+'-top.png';await page.screenshot({path,fullPage:false});shots.push({mode,part:'top',box,path});
  if(box.height>650){await page.evaluate(()=>window.scrollBy(0,610));await page.waitForTimeout(180);const path='output/playwright/audio1608/viewport-'+mode+'-bottom.png';await page.screenshot({path,fullPage:false});shots.push({mode,part:'bottom',box:await e.boundingBox(),path});}
 }
 return {viewport:page.viewportSize(),deviceScale:await page.evaluate(()=>devicePixelRatio),screenshots:shots};
}
