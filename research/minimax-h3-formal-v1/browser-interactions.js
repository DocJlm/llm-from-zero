async page => {
 const reference=await (await page.request.get('http://127.0.0.1:4203/llm-from-zero/labs/141-av-layout/interactive-arithmetic-reference-v1.json')).json();
 const r=page.locator('[data-av-reference]'),c=page.locator('[data-av-clock]'),states=[];
 for(const row of reference.layouts){
  await r.locator('[data-control="order"]').selectOption(row.input.order);await r.locator('[data-control="soundtrack"]').setChecked(row.input.soundtrack);await r.locator('[data-control="large"]').setChecked(row.input.large);await r.locator('[data-control="audio"]').selectOption(String(row.input.audio));
  await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(resolve)));
  const expectedLabel=row.labels.find(x=>x.asset_id==='sound').label;
  const actual={rows:await r.locator('[data-value="rows"]').innerText(),origin:await r.locator('[data-value="origin"]').innerText(),label:await r.locator('[data-value="sound-label"]').innerText()};
  if(actual.rows!==String(row.rows)||actual.origin!==String(row.targetOrigin)||actual.label!==expectedLabel)throw new Error(JSON.stringify({input:row.input,actual}));
  const blocks=await r.locator('.av-strips li').allTextContents();if(blocks.length!==row.blocks.length)throw new Error('block count');
  row.blocks.forEach((b,i)=>{if(!blocks[i].includes(`${b.first}–${b.last}`)||!blocks[i].includes(`${b.rows}行 · 起点${b.time}`))throw new Error('block '+i)});
  states.push({input:row.input,actual});
 }
 await r.getByRole('button',{name:'恢复参考顺序'}).click();
 const budgets=[];
 for(const n of [96,240,346]){
  await c.getByRole('button',{name:`请求${n}帧`,exact:true}).click();const ref=reference.budgets.find(x=>x.input.frames===n&&x.input.canvas===1);
  const actual={frames:await c.locator('[data-value="frames"]').innerText(),valid:await c.locator('[data-value="valid"]').innerText(),rows:await c.locator('[data-value="rows"]').innerText()};
  if(actual.frames!==`${ref.aligned} → ${ref.latent}`||actual.valid!==(ref.valid?'接受':'拒绝')||actual.rows!==ref.rows.toLocaleString('zh-CN')+'行')throw new Error(JSON.stringify({n,actual}));budgets.push({n,actual});
 }
 await c.locator('[data-control="frames"]').fill('');if(!await c.getByRole('status').isVisible()||await c.locator('[data-value="rows"]').count())throw new Error('empty input');
 await c.locator('[data-control="frames"]').fill('1.5');if(await c.locator('[data-control="frames"]').getAttribute('aria-invalid')!=='true')throw new Error('fractional invalid');
 await c.getByRole('button',{name:'恢复双时钟算例'}).click();
 const schedules=[];
 for(const points of [5,10,20]){
  await c.locator('[data-control="points"]').selectOption(String(points));
  for(const key of ['Home','End']){
   await c.locator('[data-control="step"]').focus();await c.locator('[data-control="step"]').press(key);
   const actual={video:await c.locator('[data-value="video-sigma"]').innerText(),audio:await c.locator('[data-value="audio-sigma"]').innerText(),calls:await c.locator('[data-value="calls"]').innerText(),terminal:await c.locator('[data-value="terminal"]').innerText()};
   if(actual.calls!==`${points-1}次主干调用`||actual.video!==(key==='Home'?'σ=1.0000 · t=0.0000':'σ=0.0000 · t=1.0000')||actual.audio!==actual.video)throw new Error(JSON.stringify(actual));
   if(key==='End'&&!actual.terminal.includes('终点'))throw new Error('terminal');schedules.push({points,key,actual});
  }
 }
 await c.getByRole('button',{name:'恢复双时钟算例'}).click();
 const mid=await c.locator('[data-value="video-sigma"]').innerText();if(mid==='σ=1.0000 · t=0.0000')throw new Error('reset failed');
 const report={passed:true,layout_states:states.length,states,budgets,invalid_inputs:2,keyboard_schedule_states:schedules,reset:true};page.__h3Audit.interactions=report;return report;
}
