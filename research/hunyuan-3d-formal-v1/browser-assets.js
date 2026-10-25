async page => {
 const assert=(v,m)=>{if(!v)throw Error(m)},root=page.locator('[data-surface-evidence]'),rows=[];
 await root.locator('[data-control="asset-variant"]').waitFor();
 const index=await (await page.request.get('http://127.0.0.1:4214/llm-from-zero/labs/154-star-surface/interactive/index.json')).json();
 if(!page.__starAudit){page.__starAudit={errors:[],console:[],failed:[],badResponses:[]};page.on('pageerror',e=>page.__starAudit.errors.push(String(e)));page.on('console',m=>{if(m.type()==='error')page.__starAudit.console.push(m.text())});page.on('requestfailed',r=>page.__starAudit.failed.push({url:r.url(),failure:r.failure()}));page.on('response',r=>{if(r.status()>=400)page.__starAudit.badResponses.push({url:r.url(),status:r.status()})})}
 await root.locator('[data-control="asset-mode"]').selectOption('render');
 for(const variant of index.variants){
  await root.locator('[data-control="asset-variant"]').selectOption(variant.id);
  for(let camera=0;camera<10;camera++){
   await root.locator('[data-control="asset-camera"]').selectOption(String(camera));
   for(let light=0;light<4;light++){
    await root.locator('[data-control="asset-light"]').selectOption(String(light));
    const expected=[index.variants[0],variant].map(v=>'/llm-from-zero'+v.frames[camera]['light-'+light]);
    await page.waitForFunction(urls=>{const imgs=[...document.querySelectorAll('[data-surface-evidence] .asset-pictures img')];return imgs.length===2&&imgs.every((e,i)=>e.getAttribute('src')===urls[i]&&e.complete&&e.naturalWidth===64&&!e.classList.contains('pending'))},expected);
    const gates=await root.locator('[data-gate]').evaluateAll(xs=>Object.fromEntries(xs.map(x=>[x.dataset.gate,x.textContent])));
    for(const [key,value] of Object.entries(variant.score.gates))assert(gates[key]===(value?'通过':'未通过'),'gate '+variant.id+' '+key);
    assert(await root.locator('[data-value="asset-joint"]').innerText()===(variant.score.joint_success?'通过':'未通过'),'joint');
    rows.push({variant:variant.id,camera,light,mode:'render',images:expected,gates});
   }
  }
 }
 await root.locator('[data-control="asset-variant"]').selectOption('copy_back');await root.locator('[data-control="asset-camera"]').selectOption('4');await root.locator('[data-control="asset-light"]').selectOption('3');
 await root.scrollIntoViewIfNeeded();await page.screenshot({path:'output/playwright/hunyuan-3d-formal/back-star-render.png',animations:'disabled'});
 return {passed:true,render_states:rows.length,rows,errors:page.__starAudit};
}
