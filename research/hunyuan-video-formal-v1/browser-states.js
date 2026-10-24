async page => {
 const assert=(v,m)=>{if(!v)throw Error(m)}, rows=[];
 page.__videoAudit={errors:[],console:[],failed:[]};page.on('pageerror',e=>page.__videoAudit.errors.push(String(e)));page.on('console',m=>{if(m.type()==='error')page.__videoAudit.console.push(m.text())});page.on('requestfailed',r=>page.__videoAudit.failed.push({url:r.url(),failure:r.failure()}));
 const base='http://127.0.0.1:4212/llm-from-zero/zh-cn/';
 await page.goto(base+'labs/turning-boat');const card=page.locator('[data-video-condition]');await card.waitFor();
 const range=async(locator,n)=>{await locator.evaluate((el,v)=>{el.value=String(v);el.dispatchEvent(new Event('input',{bubbles:true}))},n)};
 const text=key=>card.locator(`[data-value="${key}"]`).innerText();
 for(const mode of ['text','replace','concat'])for(const q of [5,8,16])for(const shift of [1,7,17]){
  await card.locator('[data-control="mode"]').selectOption(mode);await card.locator('[data-control="q"]').selectOption(String(q));await card.locator('[data-control="shift"]').selectOption(String(shift));
  for(const step of [0,1,q])for(const frame of [0,12]){
   await range(card.locator('[data-control="step"]'),step);await card.locator(`[data-frame="${frame}"]`).click();
   const t=(q-step)/q, current=shift*t/(1+(shift-1)*t), expected=frame===0?(mode==='replace'?0:1):current;
   assert(await text('frames')==='13','frames');assert(await text('calls')===`${step} / ${q}`,'calls');assert(Math.abs(Number(await text('model-time'))-expected)<.000001,'time');assert(await text('mask')===String(mode==='concat'&&frame===0?1:0),'mask');
   assert(await card.locator('.solve-axis li').count()===q+1,'boundaries');assert((await text('phase')).includes(step===q?'不在t=0额外求值':'Euler更新'),'phase');
   rows.push({mode,q,shift,step,frame,current,mask:await text('mask')});
  }
 }
 await card.getByRole('button',{name:'恢复这页的起点',exact:true}).click();await card.locator('[data-control="step"]').focus();await page.keyboard.press('ArrowRight');assert(await text('calls')==='1 / 8','keyboard step');
 await page.goto(base+'papers/hunyuan-video15');const sparse=page.locator('[data-video-sparse]');await sparse.waitFor();
 for(const width of [1,3,5])for(const query of [0,1,4,7,8])for(const rule of ['union','intersection']){
  await sparse.locator('[data-control="width"]').selectOption(String(width));await range(sparse.locator('[data-control="query"]'),query);await sparse.locator('[data-control="rule"]').selectOption(rule);
  const half=(width-1)/2,center=Math.max(half,Math.min(8-half,query)),window=Array.from({length:width},(_,i)=>center-half+i),dynamic=[1,3,5];
  const chosen=rule==='union'?[...new Set([...window,...dynamic])].sort((a,b)=>a-b):dynamic.filter(n=>window.includes(n));
  assert(await sparse.locator('[data-value="allowed"]').innerText()===(chosen.length?`{${chosen.join(', ')}}`:'∅（空集）'),'chosen set');
  rows.push({width,query,rule,window,chosen});
 }
 await sparse.getByRole('button',{name:'清空动态集合',exact:true}).click();assert(await sparse.locator('[data-value="allowed"]').innerText()==='∅（空集）','empty AND');await sparse.locator('[data-control="rule"]').selectOption('union');assert(await sparse.locator('[data-value="union-count"]').innerText()==='5 / 9','empty OR window');
 await sparse.getByRole('button',{name:'恢复这页的起点',exact:true}).click();await sparse.locator('[data-block="2"]').click();assert(await sparse.locator('[data-block="2"]').getAttribute('aria-pressed')==='true','toggle on');await sparse.locator('[data-block="2"]').focus();await page.keyboard.press('Space');assert(await sparse.locator('[data-block="2"]').getAttribute('aria-pressed')==='false','keyboard toggle');
 return {passed:true,condition_states:162,sparse_states:30,keyboard_and_reset:true,empty_sets_checked:true,rows,errors:page.__videoAudit};
}
