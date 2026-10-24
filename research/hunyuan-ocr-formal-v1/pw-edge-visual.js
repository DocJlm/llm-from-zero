async page => {
 await page.goto('http://127.0.0.1:4210/llm-from-zero/zh-cn/labs/faithful-cells');const draft=page.locator('[data-ocr-draft]');await draft.waitFor();await page.setViewportSize({width:320,height:1000});await page.emulateMedia({colorScheme:'dark',reducedMotion:'reduce'});const rows=[],screenshots=[];
 for(const [name,scenario,pause,stage] of [['rejected-suffix','first','99',1],['pause-one','all','1',2],['confirmed-eos','confirmed','99',2]]){
  await draft.locator('[data-control="scenario"]').selectOption(scenario);await draft.locator('[data-control="pause"]').selectOption(pause);await draft.locator('[data-stage="'+stage+'"]').click();
  await draft.locator('.ocr-slots').evaluate(e=>scrollTo({top:e.getBoundingClientRect().top+scrollY-90,behavior:'instant'}));await page.waitForTimeout(350);
  const row=await draft.evaluate(root=>{const r=root.getBoundingClientRect(),over=[];for(const el of root.querySelectorAll('.ocr-slots span,.ocr-status dt,.ocr-status dd,[data-value]')){const b=el.getBoundingClientRect();if(b.width&&(b.left<r.left-1||b.right>r.right+1))over.push(el.textContent)}return {status:root.querySelector('[data-value="status"]').textContent,pending:root.querySelector('[data-value="pending"]').textContent,committed:root.querySelector('[data-value="committed"]').textContent,over,client:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth}});
  if(row.over.length||row.scroll>row.client+1)throw Error('Dynamic layout '+JSON.stringify(row));rows.push({name,...row});
  const file='output/playwright/hunyuan-ocr-formal/draft-'+name+'-320-v1.png';await page.screenshot({path:file,animations:'disabled'});screenshots.push(file);
 }
 return {passed:true,rows,screenshots};
}
