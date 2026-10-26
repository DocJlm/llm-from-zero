async page => {
 const audit={errors:[],console:[],failedRequests:[]},base='http://127.0.0.1:4225/llm-from-zero/';
 page.on('pageerror',e=>audit.errors.push(String(e)));
 page.on('console',m=>{if(['error','warning'].includes(m.type()))audit.console.push({url:page.url(),text:m.text(),location:m.location()})});
 page.on('requestfailed',r=>audit.failedRequests.push({url:r.url(),reason:r.failure()?.errorText}));
 for(const slug of ['models/seed-vision','papers/bagel','papers/seed-vl']){
  await page.goto(base+'zh-cn/'+slug);await page.locator('.reading-toolbar').waitFor();
  if(slug==='papers/bagel')await page.locator('[data-bagel-mechanism]').waitFor();
  if(slug==='papers/seed-vl')await page.locator('[data-vision-budget]').waitFor();
  await page.waitForTimeout(350);
 }
 const waiting=page.waitForEvent('download');await page.getByRole('link',{name:'Seed视觉伴随包',exact:true}).click();
 const d=await waiting;await d.saveAs('output/playwright/seed-vision-formal-v1/downloaded-seed-vision-v2.zip');
 if(await d.failure()!==null)throw Error('Download failure');
 const unexpected=audit.failedRequests.filter(x=>!(x.url===base+'labs/seed-vision/seed-vision-v1.zip'&&x.reason==='net::ERR_ABORTED'));
 if(audit.errors.length||audit.console.length||unexpected.length)throw Error(JSON.stringify(audit));
 return {passed:true,fresh_browser_context:true,page_loads:3,browser_downloads:1,audit,prior_warning_not_claimed_resolved:true};
}
