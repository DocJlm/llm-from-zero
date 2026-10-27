async page => {
 page.__mistralAudit={errors:[],consoleErrors:[],consoleWarnings:[],failedRequests:[]};
 page.on('pageerror',e=>page.__mistralAudit.errors.push(String(e)));
 page.on('console',m=>{if(m.type()==='error')page.__mistralAudit.consoleErrors.push(m.text());if(m.type()==='warning')page.__mistralAudit.consoleWarnings.push(m.text())});
 page.on('requestfailed',r=>page.__mistralAudit.failedRequests.push({url:r.url(),reason:r.failure()?.errorText}));
 return {url:page.url(),auditStarted:true};
}
