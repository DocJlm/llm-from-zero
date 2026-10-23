async page => {
 const reference=await(await page.request.get('http://127.0.0.1:4204/llm-from-zero/labs/142-music-hierarchy/interactive-arithmetic-reference-v1.json')).json(),h=page.locator('[data-music-hierarchy]'),w=page.locator('[data-music-window]'),states=[],windows=[];
 for(const frame of [0,1,2,3]){
  await h.locator('[data-control="frame"]').focus();await h.locator('[data-control="frame"]').press('Home');for(let j=0;j<frame;j++)await h.locator('[data-control="frame"]').press('ArrowRight');
  for(const depth of [0,1,2,3,4,5,6,7]){
   await h.locator('[data-control="depth"]').selectOption(String(depth));
   for(const leak of [false,true]){
    await h.locator('[data-control="leak"]').setChecked(leak);await page.evaluate(()=>new Promise(r=>requestAnimationFrame(r)));
    const ref=reference.visibility.find(x=>x.input.frame===frame&&x.input.depth===depth&&x.input.leak===leak),actual=await h.locator('[data-cell]').evaluateAll(es=>es.filter(e=>['history','local','leaked'].includes(e.dataset.role)).map(e=>e.dataset.cell.split('-').map(Number)));
    if(JSON.stringify(actual)!==JSON.stringify(ref.visible))throw new Error('visibility');
    const values={history:await h.locator('[data-value="history"]').innerText(),local:await h.locator('[data-value="local"]').innerText(),leak:await h.locator('[data-value="leak"]').innerText(),predictor:await h.locator('[data-value="predictor"]').innerText()};
    if(values.history!==String(ref.history)||values.local!==String(ref.local)||values.leak!==(leak?'是':'否')||values.predictor!==(depth===0?'全局模型':'局部模型'))throw new Error(JSON.stringify(values));states.push({frame,depth,leak,visible:actual.length,values});
   }
  }
 }
 await h.getByRole('button',{name:'恢复层次算例'}).click();
 for(const frames of [1,200,201,300,301,7500,9000]){
  await w.locator('[data-control="frames"]').fill(String(frames));const ref=reference.windows.find(x=>x.frames===frames),p=ref.plan;
  for(const steps of [10,30])for(const cfg of [true,false])for(const crop of [true,false]){
   await w.locator('[data-control="steps"]').selectOption(String(steps));await w.locator('[data-control="cfg"]').setChecked(cfg);await w.locator('[data-control="crop"]').setChecked(crop);await page.evaluate(()=>new Promise(r=>requestAnimationFrame(r)));
   const count=p.chunks.length,kept=crop?p.kept_latents:ref.uncropped_latents,values={chunks:await w.locator('[data-value="chunks"]').innerText(),calls:await w.locator('[data-value="calls"]').innerText(),samples:await w.locator('[data-value="samples"]').innerText(),seconds:await w.locator('[data-value="seconds"]').innerText()};
   if(values.chunks!==String(count)||values.calls!==(count*steps*(cfg?2:1)).toLocaleString('zh-CN')||values.samples!==(kept*512).toLocaleString('zh-CN')+'个采样/声道'||values.seconds!==(kept*512/44100).toFixed(6)+'秒')throw new Error(JSON.stringify({frames,steps,cfg,crop,values}));
   await w.locator('[data-control="chosen"]').selectOption(String(count-1));if(await w.locator('[data-value="carry"]').innerText()!=='最后一窗，无需传递')throw new Error('lastcarry');await w.locator('[data-control="chosen"]').selectOption('0');
   if(count>1&&(await w.locator('[data-value="carry"]').innerText())!=='[345, 517)')throw new Error('firstcarry');windows.push({frames,steps,cfg,crop,values});
  }
 }
 for(const value of ['', '0','300.5','9001']){await w.locator('[data-control="frames"]').fill(value);if(!await w.getByRole('status').isVisible()||await w.locator('[data-value="chunks"]').count())throw new Error('invalid frame '+value)}
 await w.getByRole('button',{name:'恢复分窗算例'}).click();
 const report={passed:true,states,visibility_states:states.length,window_states:windows,window_state_count:windows.length,invalid_inputs:4,keyboard_frame_control:true,reset:true};page.__musicAudit.interactions=report;return report;
}
