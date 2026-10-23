async page => {
 const el=page.locator('audio[aria-label="Lab142原创程序信号，非神经模型生成"]');await el.waitFor();
 const before=await el.evaluate(a=>({src:a.currentSrc||a.src,preload:a.preload,controls:a.controls,paused:a.paused}));if(!before.src.includes('/llm-from-zero/labs/142-music-hierarchy/material-v1--motif.wav')||before.preload!=='none'||!before.controls)throw new Error('audio source/control');
 await el.evaluate(a=>{a.preload='metadata';a.load()});await page.waitForFunction(()=>document.querySelector('audio')?.readyState>=1);
 const duration=await el.evaluate(a=>a.duration);if(Math.abs(duration-85333/8000)>1e-6)throw new Error('duration');
 await el.evaluate(async a=>{a.muted=true;await a.play()});await page.waitForFunction(()=>document.querySelector('audio').currentTime>0);await el.evaluate(a=>{a.pause();a.currentTime=2});await page.waitForFunction(()=>Math.abs(document.querySelector('audio').currentTime-2)<.1);
 const seek=await el.evaluate(a=>({time:a.currentTime,paused:a.paused,error:a.error?.code||null}));if(!seek.paused||seek.error)throw new Error('pause/seek');await el.evaluate(a=>{a.currentTime=0;a.muted=false});
 await page.setViewportSize({width:390,height:1000});const image=page.locator('.vp-doc img[alt="原创程序信号的左右声道包络"]');await image.evaluate(e=>scrollTo({top:e.getBoundingClientRect().top+scrollY-110,behavior:'instant'}));await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));const bbox=await image.boundingBox();if(bbox.y<80||bbox.y>140||!await image.evaluate(e=>e.complete&&e.naturalWidth>0))throw new Error('material framing');
 const path='output/playwright/minimax-music3-formal/material-player-390.png';await page.screenshot({path});await page.setViewportSize({width:1365,height:1000});const report={passed:true,before,duration,muted_playback_checked:true,seek,actual_listening:false,screenshots:[path]};page.__musicAudit.audio=report;return report;
}
