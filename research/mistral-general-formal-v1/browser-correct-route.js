async page => {
 const before={url:page.url(),audit:page.__mistralGeneralAudit};
 if(before.url!=='http://127.0.0.1:4234/llm-from-zero/labs/revision-ledger')throw Error('unexpected previous URL');
 page.__mistralGeneralAudit={errors:[],consoleErrors:[],consoleWarnings:[],failedRequests:[]};
 await page.goto('http://127.0.0.1:4234/llm-from-zero/zh-cn/labs/revision-ledger');
 await page.locator('[data-revision-ledger]').waitFor();
 return {passed:true,previous_misnavigation_retained:before,reason:'Initial QA goto omitted the zh-cn segment; no source or server change.',corrected_url:page.url(),audit:page.__mistralGeneralAudit};
}
