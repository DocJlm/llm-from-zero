async page => {
 page.__proofAudit={errors:[],consoleErrors:[],failedRequests:[]};
 page.on('pageerror',e=>page.__proofAudit.errors.push(String(e)));
 page.on('console',m=>{if(m.type()==='error')page.__proofAudit.consoleErrors.push(m.text())});
 page.on('requestfailed',r=>page.__proofAudit.failedRequests.push({url:r.url(),reason:r.failure()?.errorText}));
 return {url:page.url(),audit:page.__proofAudit};
}
