async page => {
 const base='http://127.0.0.1:4223/llm-from-zero/zh-cn/';
 for(const slug of ['models/seed-continuous','papers/cola']){
  await page.goto(base+slug);await page.locator('.reading-toolbar').waitFor();if(slug==='papers/cola'){await page.locator('[data-cola-block]').waitFor();await page.locator('[data-cola-probability]').waitFor()}
 }
 const audit=page.__colaAudit??null;if(!audit)throw Error('missing audit');
 const download='http://127.0.0.1:4223/llm-from-zero/labs/cola/cola-companion-v1.zip';
 const unexpected=audit.failedRequests.filter(x=>!(x.url===download&&x.reason==='net::ERR_ABORTED'));
 if(audit.errors.length||audit.consoleErrors.length||unexpected.length)throw Error(JSON.stringify(audit));
 return {passed:true,audit,unexpected_failed_requests:unexpected};
}
