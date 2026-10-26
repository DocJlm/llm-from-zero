async page => {
 page.__seedVideoAudit={errors:[],consoleErrors:[],consoleWarnings:[],failedRequests:[]};
 page.on('pageerror',e=>page.__seedVideoAudit.errors.push(String(e)));
 page.on('console',m=>{if(m.type()==='error')page.__seedVideoAudit.consoleErrors.push(m.text());if(m.type()==='warning')page.__seedVideoAudit.consoleWarnings.push(m.text())});
 page.on('requestfailed',r=>page.__seedVideoAudit.failedRequests.push({url:r.url(),reason:r.failure()?.errorText}));
 return {url:page.url(),auditStarted:true};
}
