async page => {
 const events=[],requests=[],responses=[],failures=[];let phase='enter';
 const record=r=>r.url().includes('material-v1--motif.wav');
 const onRequest=r=>{if(record(r))requests.push({phase,url:r.url(),range:r.headers().range,time:Date.now()})},onResponse=r=>{if(record(r))responses.push({phase,url:r.url(),status:r.status(),headers:r.headers(),time:Date.now()})},onFailure=r=>{if(record(r))failures.push({phase,url:r.url(),failure:r.failure(),time:Date.now()})};
 page.on('request',onRequest);page.on('response',onResponse);page.on('requestfailed',onFailure);
 const originalFailures=[...page.__musicAudit.failedRequests];await page.goto('http://127.0.0.1:4204/llm-from-zero/zh-cn/labs/music-hierarchy');await page.waitForLoadState('networkidle');
 const el=page.locator('audio');await el.evaluate(a=>{window.__audioEvents=[];for(const name of ['loadstart','loadedmetadata','loadeddata','canplay','play','playing','pause','seeking','seeked','abort','emptied','error'])a.addEventListener(name,()=>window.__audioEvents.push({event:name,readyState:a.readyState,networkState:a.networkState,time:a.currentTime,error:a.error?.code||null,at:Date.now()}))});
 phase='load-metadata';await el.evaluate(a=>{a.preload='metadata';a.load()});await page.waitForFunction(()=>document.querySelector('audio').readyState>=1);
 phase='muted-play';await el.evaluate(async a=>{a.muted=true;await a.play()});await page.waitForFunction(()=>document.querySelector('audio').currentTime>.1);
 phase='pause-seek';await el.evaluate(a=>{a.pause();a.currentTime=2});await page.waitForFunction(()=>!document.querySelector('audio').seeking&&Math.abs(document.querySelector('audio').currentTime-2)<.1);
 phase='rewind';await el.evaluate(a=>a.currentTime=0);await page.waitForFunction(()=>!document.querySelector('audio').seeking);events.push(...await page.evaluate(()=>window.__audioEvents));
 const state=await el.evaluate(a=>({duration:a.duration,error:a.error?.code||null,readyState:a.readyState,networkState:a.networkState,paused:a.paused}));if(state.error||state.duration!==10.666625||!state.paused)throw new Error('decode failed');
 phase='leave';await page.goto('http://127.0.0.1:4204/llm-from-zero/zh-cn/models/minimax-music3');await page.waitForLoadState('networkidle');
 const geometry=[];for(const width of [390,320]){await page.setViewportSize({width,height:900});const el=page.locator('.vp-doc .katex-display').first(),g=await el.evaluate(e=>({client:e.clientWidth,scroll:e.scrollWidth,overflow:getComputedStyle(e).overflowX,tabindex:e.getAttribute('tabindex')}));await el.evaluate(e=>e.scrollLeft=0);await el.focus();await el.press('ArrowRight');await page.waitForFunction(()=>document.activeElement.scrollLeft>0);geometry.push({width,...g,keyboard_moved:await el.evaluate(e=>e.scrollLeft)});if(!['auto','scroll'].includes(g.overflow))throw new Error('formula overflow')};await page.setViewportSize({width:1365,height:1000});
 page.off('request',onRequest);page.off('response',onResponse);page.off('requestfailed',onFailure);
 const report={passed:true,originalFailures,events,requests,responses,failures,state,formula_geometry:geometry,actual_listening:false};page.__musicAudit.audioDiagnostic=report;return report;
}
