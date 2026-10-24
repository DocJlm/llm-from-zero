async page => {
 const base='http://127.0.0.1:4210/llm-from-zero/zh-cn/',checks=[],copies=[];
 for(const [from,to] of [
  ['models/hunyuan-ocr','papers/hunyuan-ocr10'],
  ['papers/hunyuan-ocr10','labs/faithful-cells'],
  ['labs/faithful-cells','papers/hunyuan-ocr15'],
  ['papers/hunyuan-ocr15','models/hunyuan-ocr']
 ]){
  await page.goto(base+from);const link=page.locator('.vp-doc a[href="/llm-from-zero/zh-cn/'+to+'"]').first();await link.click();await page.waitForFunction(to=>location.pathname.endsWith('/'+to),to);await page.locator('.vp-doc h1').waitFor();checks.push({from,to,title:await page.locator('.vp-doc h1').innerText()});
 }
 await page.goto(base+'labs/faithful-cells');await page.locator('[data-ocr-faithful]').waitFor();await page.context().grantPermissions(['clipboard-read','clipboard-write']);
 const buttons=page.locator('.vp-doc div[class*="language-"] button.copy');if(await buttons.count()!==4)throw Error('Code count');
 for(let i=0;i<4;i++){
  const b=buttons.nth(i);await b.scrollIntoViewIfNeeded();const expected=await b.locator('..').locator('code').innerText();await b.click({force:true});await page.waitForFunction(text=>navigator.clipboard.readText().then(value=>value.trim()===text.trim()),expected);copies.push({index:i,text:await page.evaluate(()=>navigator.clipboard.readText())});
 }
 const [download]=await Promise.all([page.waitForEvent('download'),page.getByRole('link',{name:'下载完整Lab150 CPU实验包',exact:true}).click()]);
 const saved='output/playwright/hunyuan-ocr-formal/faithful-cells-download-v1.zip';await download.saveAs(saved);if(await download.failure())throw Error(await download.failure());
 return {passed:true,checks,copies,download:{filename:download.suggestedFilename(),path:saved,url:download.url()}};
}
