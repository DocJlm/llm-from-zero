async page => {
 const assert=(ok,msg)=>{if(!ok)throw Error(msg)},base='http://127.0.0.1:4213/llm-from-zero/';
 await page.goto(base+'zh-cn/labs/beat-preservation');const panel=page.locator('[data-audio-evidence]');await panel.locator('[data-curve-id]').waitFor();
 const reference=await page.evaluate(async()=>{const r=await fetch('/llm-from-zero/labs/153-beat-preservation/interactive/index.json');return r.json()}),states=[];
 const label=x=>x===null?'不适用':x?'通过':'未通过';
 for(const task of reference.tasks){
  await panel.getByLabel('希望改变什么').selectOption(String(task.id));
  for(const variant of reference.variants){
   await panel.getByLabel('拿哪条输出来检查').selectOption(variant.id);const id=`t${task.id}-${variant.id}`,expected=reference.cases.find(c=>c.id===id);
   await page.waitForFunction(id=>document.querySelector('[data-audio-evidence] [data-curve-id]')?.getAttribute('data-curve-id')===id,id);
   await page.waitForFunction(()=>{const a=document.querySelector('[data-output-audio]');return a&&a.readyState>=1&&Number.isFinite(a.duration)});
   const actual=await panel.evaluate(el=>({change:el.querySelector('[data-value="change"]').textContent.trim(),preserve:el.querySelector('[data-value="preserve"]').textContent.trim(),strict:el.querySelector('[data-value="strict"]').textContent.trim(),kind:el.querySelector('[data-value="kind"]').textContent,metrics:Object.fromEntries([...el.querySelectorAll('[data-metric]')].map(x=>[x.getAttribute('data-metric'),x.textContent.trim()])),audio:{src:el.querySelector('[data-output-audio]').getAttribute('src'),duration:el.querySelector('[data-output-audio]').duration,paused:el.querySelector('[data-output-audio]').paused},curves:el.querySelectorAll('.evidence-curves svg').length}));
   assert(actual.change===label(expected.target_window_pass)&&actual.preserve===label(expected.result.preservation_applicable?expected.result.conditions.preservation:null)&&actual.strict===(expected.result.strict?'严格成功':'未严格成功'),'verdict '+id);
   for(const [key,passed] of Object.entries(expected.result.conditions))assert(actual.metrics[key]===label(key==='preservation'&&!expected.result.preservation_applicable?null:passed),'metric '+id+' '+key);
   assert(actual.kind.includes(expected.kind==='rule'?'规则构造':'实际模型输出')&&actual.audio.src.endsWith(expected.wav)&&actual.audio.duration===4&&actual.audio.paused&&actual.curves===4,'file identity/duration/autoplay '+id);states.push({id,...actual});
  }
 }
 // Rapid selection must not let a stale curve overwrite the newest request.
 await panel.getByLabel('希望改变什么').selectOption('3');for(const value of ['correct','timed','half','background','pooled','copy'])await panel.getByLabel('拿哪条输出来检查').selectOption(value);
 await page.waitForFunction(()=>document.querySelector('[data-curve-id]')?.getAttribute('data-curve-id')==='t3-copy');
 const playback=await panel.locator('[data-output-audio]').evaluate(async audio=>{audio.muted=true;await audio.play();await new Promise(r=>setTimeout(r,250));const r={muted:audio.muted,currentTime:audio.currentTime,paused:audio.paused};audio.pause();return r});assert(playback.muted&&playback.currentTime>0&&!playback.paused,'muted playback clock');
 await panel.getByRole('button',{name:'改看规则答案',exact:true}).click();await page.waitForFunction(()=>document.querySelector('[data-curve-id]')?.getAttribute('data-curve-id')==='t3-correct');assert(await panel.locator('[data-output-audio]').evaluate(a=>a.paused),'selection pauses playback');
 await panel.getByRole('button',{name:'恢复这页的起点',exact:true}).click();await page.waitForFunction(()=>document.querySelector('[data-curve-id]')?.getAttribute('data-curve-id')==='t3-copy');await panel.screenshot({path:'output/playwright/hunyuan-audio-formal/evidence-desktop.png'});
 return {passed:true,case_states:states.length,metric_cells:states.length*7,autoplay_absent:true,rapid_selection_latest_wins:true,muted_playback:playback,audio_listened:false,states};
}
