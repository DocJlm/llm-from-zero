async page => {
 await page.setViewportSize({width:390,height:1000});await page.emulateMedia({reducedMotion:'reduce'});
 const material=page.locator('.vp-doc img[alt="原创运动输入的八个时间切片"]');await material.waitFor();
 await material.evaluate(el=>scrollTo({top:el.getBoundingClientRect().top+scrollY-130,behavior:'instant'}));
 await page.waitForFunction(()=>{const e=document.querySelector('.vp-doc img[alt="原创运动输入的八个时间切片"]');return e?.complete&&e.naturalWidth>0&&Math.abs(e.getBoundingClientRect().top-130)<3});
 const before=await material.boundingBox();const path='output/playwright/minimax-h3-formal/original-material-v2-390.png';await page.screenshot({path});const after=await material.boundingBox();
 if(Math.abs(before.y-after.y)>1||after.y<100||after.y>140||after.y+after.height>1000)throw new Error('material framing');
 const report={passed:true,before,after,screenshots:[path],replaces_invalid_capture:'original-material-390.png',note:'Previous capture landed on earlier section during post-reload bookmark restoration; this capture checks visible image bounds before/after.'};page.__h3Audit.material=report;return report;
}
