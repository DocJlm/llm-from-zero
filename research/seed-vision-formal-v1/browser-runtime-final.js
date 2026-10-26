async page => {
 const base='http://127.0.0.1:4225/llm-from-zero/zh-cn/';
 for(const slug of ['models/seed-vision','papers/seed-vl','papers/bagel']){
  await page.goto(base+slug);await page.locator('.reading-toolbar').waitFor();
  if(slug==='papers/seed-vl')await page.locator('[data-vision-budget]').waitFor();
  if(slug==='papers/bagel')await page.locator('[data-bagel-mechanism]').waitFor();
 }
 const audit=page.__seedVisionAudit;if(!audit)throw Error('missing runtime audit');
 const download='http://127.0.0.1:4225/llm-from-zero/labs/seed-vision/seed-vision-v1.zip';
 const unexpected=audit.failedRequests.filter(x=>!(x.url===download&&x.reason==='net::ERR_ABORTED'));
 if(audit.errors.length||audit.consoleErrors.length||unexpected.length)throw Error(JSON.stringify(audit));
 return {passed:true,audit,unexpected_failed_requests:unexpected};
}
