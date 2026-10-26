async page => {
 page.__seedImageAudit={errors:[],consoleErrors:[],consoleWarnings:[],failedRequests:[]};
 page.on('pageerror',e=>page.__seedImageAudit.errors.push(String(e)));
 page.on('console',m=>{if(m.type()==='error')page.__seedImageAudit.consoleErrors.push(m.text());if(m.type()==='warning')page.__seedImageAudit.consoleWarnings.push(m.text())});
 page.on('requestfailed',r=>page.__seedImageAudit.failedRequests.push({url:r.url(),reason:r.failure()?.errorText}));
 return {url:page.url(),auditStarted:true};
}
