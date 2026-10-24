async page => {
 const base='http://127.0.0.1:4212/llm-from-zero/zh-cn/',shots=[],frames=[];
 const assert=(v,m)=>{if(!v)throw Error(m)};
 await page.goto(base+'labs/turning-boat');const card=page.locator('[data-video-condition]');await card.waitFor();
 for(let i=0;i<13;i++){
  await card.locator(`[data-frame="${i}"]`).click();await page.waitForFunction(n=>{const img=document.querySelector('[data-video-condition] img');return img?.src.endsWith(`/rule-frames/${n}.png`)&&img.complete&&img.naturalWidth===32&&img.naturalHeight===32},i);
  frames.push({frame:i,alt:await card.locator('img').getAttribute('alt')});
 }
 for(const [slug,selector,name] of [['labs/turning-boat','[data-video-condition]','condition'],['papers/hunyuan-video15','[data-video-sparse]','sparse']]){
  await page.goto(base+slug);await page.locator(selector).waitFor();await page.getByRole('button',{name:'阅读设置',exact:true}).click();await page.getByRole('button',{name:'恢复默认',exact:true}).click();await page.keyboard.press('Escape');
  for(const [width,dark] of [[390,false],[390,true],[1100,false]]){
   await page.setViewportSize({width,height:900});await page.evaluate(d=>document.documentElement.classList.toggle('dark',d),dark);
   const path=`output/playwright/hunyuan-video-formal/widget-${name}-${width}-${dark?'dark':'light'}.png`;
   await page.locator(selector).screenshot({path,animations:'disabled'});shots.push(path);
  }
 }
 await page.goto(base+'papers/hunyuan-video');await page.locator('.reading-toolbar').waitFor();await page.setViewportSize({width:320,height:900});await page.evaluate(()=>document.documentElement.classList.remove('dark'));
 await page.getByRole('button',{name:'阅读设置',exact:true}).click();await page.locator('#reading-preferences input[min="16"]').fill('22');await page.keyboard.press('Escape');
 const paragraph=page.locator('.vp-doc p').filter({hasText:'视频研究从各规模'});assert(await paragraph.count()===1,'coefficient paragraph');
 const path='output/playwright/hunyuan-video-formal/repaired-coefficients-320.png';await paragraph.screenshot({path});shots.push(path);
 assert(await page.evaluate(()=>document.body.scrollWidth)<=320,'repaired width');
 return {passed:true,rule_frames_decoded:13,rule_frame_selection_is_not_full_video_playback:true,frames,shots,coefficient_viewport:320,coefficient_font:22};
}
