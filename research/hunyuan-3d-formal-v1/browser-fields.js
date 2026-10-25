async page => {
 const assert=(v,m)=>{if(!v)throw Error(m)},root=page.locator('[data-surface-evidence]'),rows=[];
 const index=await (await page.request.get('http://127.0.0.1:4214/llm-from-zero/labs/154-star-surface/interactive/index.json')).json();
 for(const variant of index.variants){
  await root.locator('[data-control="asset-variant"]').selectOption(variant.id);
  for(let camera=0;camera<10;camera++){
   await root.locator('[data-control="asset-camera"]').selectOption(String(camera));
   for(const mode of ['albedo','metal','rough','star']){
    await root.locator('[data-control="asset-mode"]').selectOption(mode);assert(await root.locator('[data-control="asset-light"]').isDisabled(),'material ignores display light');
    const expected=[index.variants[0],variant].map(v=>'/llm-from-zero'+v.frames[camera][mode]);
    await page.waitForFunction(urls=>{const imgs=[...document.querySelectorAll('[data-surface-evidence] .asset-pictures img')];return imgs.length===2&&imgs.every((e,i)=>e.getAttribute('src')===urls[i]&&e.complete&&e.naturalWidth===64&&!e.classList.contains('pending'))},expected);
    rows.push({variant:variant.id,camera,mode,images:expected});
   }
  }
 }
 await root.locator('[data-control="asset-variant"]').selectOption('copy_back');await root.getByRole('button',{name:'检查背面星标签',exact:true}).click();
 assert(await root.locator('[data-control="asset-camera"]').inputValue()==='4'&&await root.locator('[data-control="asset-mode"]').inputValue()==='star','back shortcut');
 await root.scrollIntoViewIfNeeded();await page.screenshot({path:'output/playwright/hunyuan-3d-formal/back-star-label.png',animations:'disabled'});
 await root.getByRole('button',{name:'恢复这页的起点',exact:true}).click();assert(await root.locator('[data-control="asset-mode"]').inputValue()==='render','reset');
 return {passed:true,field_states:rows.length,shortcut_and_reset:true,rows,errors:page.__starAudit};
}
