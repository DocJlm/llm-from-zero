async page => {
 const base='http://127.0.0.1:4225/llm-from-zero/zh-cn/',rows=[];
 if(!page.__seedVisionDetailedAudit)throw Error('missing detailed followup audit');
 for(let repeat=0;repeat<3;repeat++)for(const slug of ['models/seed-vision','papers/seed-vl','papers/bagel']){
  await page.goto(base+slug);await page.locator('.reading-toolbar').waitFor();
  if(slug==='papers/seed-vl')await page.locator('[data-vision-budget]').waitFor();
  if(slug==='papers/bagel')await page.locator('[data-bagel-mechanism]').waitFor();
  await page.waitForTimeout(350);rows.push({repeat,slug});
 }
 const detailed=page.__seedVisionDetailedAudit,historical=page.__seedVisionAudit;
 const url='http://127.0.0.1:4225/llm-from-zero/labs/seed-vision/seed-vision-v1.zip';
 const unexpected=historical.failedRequests.filter(x=>!(x.url===url&&x.reason==='net::ERR_ABORTED'));
 if(detailed.events.length||historical.errors.length||unexpected.length)throw Error(JSON.stringify({detailed,historical,unexpected}));
 if(historical.consoleErrors.length!==1||historical.consoleErrors[0]!=='Hydration completed but contains mismatches.')throw Error('Historical audit changed');
 return {followup_passed:true,rows,detailed,historical,unexpected_failed_requests:unexpected,
  historical_warning_resolved:false,historical_warning_root_cause:'not established; not reproduced by seven-route sweep, complete reader repeat and nine further page loads',
  whole_book_runtime_gate_complete:false};
}
