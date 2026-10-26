async page => {
 page.__seedVisionAudit={errors:[],consoleErrors:[],failedRequests:[]};
 page.on('pageerror',e=>page.__seedVisionAudit.errors.push(String(e)));
 page.on('console',m=>{if(m.type()==='error')page.__seedVisionAudit.consoleErrors.push(m.text())});
 page.on('requestfailed',r=>page.__seedVisionAudit.failedRequests.push({url:r.url(),reason:r.failure()?.errorText}));
 return {url:page.url(),audit:page.__seedVisionAudit};
}
