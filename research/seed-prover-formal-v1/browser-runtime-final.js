async page => {
 const base='http://127.0.0.1:4224/llm-from-zero/zh-cn/';
 for(const slug of ['models/seed-formal-math','papers/seed-prover','papers/seed-prover-15']){
  await page.goto(base+slug);await page.locator('.reading-toolbar').waitFor();
  if(slug==='papers/seed-prover')await page.locator('[data-proof-budget]').waitFor();
  if(slug==='papers/seed-prover-15')await page.locator('[data-proof-dependency]').waitFor();
 }
 const audit=page.__proofAudit;if(!audit)throw Error('missing runtime audit');
 const download='http://127.0.0.1:4224/llm-from-zero/labs/proof-search/proof-search-v1.zip';
 const unexpected=audit.failedRequests.filter(x=>!(x.url===download&&x.reason==='net::ERR_ABORTED'));
 if(audit.errors.length||audit.consoleErrors.length||unexpected.length)throw Error(JSON.stringify(audit));
 return {passed:true,audit,unexpected_failed_requests:unexpected};
}
