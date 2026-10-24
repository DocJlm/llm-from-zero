async page => {
 await page.goto('http://127.0.0.1:4210/llm-from-zero/zh-cn/labs/faithful-cells');await page.locator('[data-ocr-faithful]').waitFor();
 const card=page.locator('[data-ocr-faithful]'),draft=page.locator('[data-ocr-draft]'),screenshots=[];
 const mutation=card.locator('[data-control="mutation"]');await mutation.focus();const original=await mutation.inputValue();await mutation.press('ArrowDown');await mutation.press('Enter');if(await mutation.inputValue()===original)throw Error('Keyboard select');
 await card.getByRole('button',{name:'回到改字后沿用原答案'}).focus();await page.keyboard.press('Enter');if(await mutation.inputValue()!=='letter')throw Error('Keyboard card reset');
 await draft.getByRole('button',{name:'2 · 目标验证',exact:true}).focus();await page.keyboard.press('Enter');if(await draft.locator('[data-stage="1"]').getAttribute('aria-pressed')!=='true')throw Error('Keyboard stage');
 const labels=await draft.locator('.ocr-slots li>span').allTextContents();if(labels[2]!=='后续不再采用'||labels[3]!=='后续不再采用')throw Error('Unused suffix');
 await draft.getByRole('button',{name:'重置这一轮',exact:true}).focus();await page.keyboard.press('Enter');
 for(const [name,width,dark,selector] of [
  ['card-wide',1365,false,'[data-ocr-faithful]'],
  ['draft-wide',1365,false,'[data-ocr-draft]'],
  ['card-mobile',320,false,'[data-ocr-faithful]'],
  ['card-results-mobile',320,false,'.faithful-answer'],
  ['draft-mobile-dark',390,true,'[data-ocr-draft]'],
  ['draft-results-mobile-dark',390,true,'.ocr-slots']
 ]){
  await page.setViewportSize({width,height:width>1000?1500:844});await page.emulateMedia({colorScheme:dark?'dark':'light',reducedMotion:'reduce'});
  await page.waitForFunction(d=>document.documentElement.classList.contains('dark')===d,dark);
  await page.locator(selector).evaluate(e=>scrollTo({top:e.getBoundingClientRect().top+scrollY-135,behavior:'instant'}));await page.waitForTimeout(350);
  const file='output/playwright/hunyuan-ocr-formal/'+name+'-v1.png';await page.screenshot({path:file,animations:'disabled'});screenshots.push(file);
 }
 await draft.locator('details summary').click();await draft.locator('.ocr-masks').evaluate(e=>scrollTo({top:e.getBoundingClientRect().top+scrollY-135,behavior:'instant'}));await page.waitForTimeout(350);
 const masks=await draft.locator('.ocr-masks table').evaluateAll(ts=>ts.map(t=>[...t.querySelectorAll('tbody tr')].map(tr=>[...tr.querySelectorAll('td')].map(td=>Number(td.textContent)))));
 if(JSON.stringify(masks)!==JSON.stringify([[[1,1,1,1],[1,1,1,1],[1,1,1,1],[1,1,1,1]],[[1,0,0,0],[1,1,0,0],[1,1,1,0],[1,1,1,1]]]))throw Error('Masks');
 const file='output/playwright/hunyuan-ocr-formal/draft-masks-mobile-dark-v1.png';await page.screenshot({path:file,animations:'disabled'});screenshots.push(file);await draft.locator('details summary').click();
 return {passed:true,keyboard_select:true,keyboard_resets:true,keyboard_stage:true,unusedSuffix:labels,masks,screenshots};
}
