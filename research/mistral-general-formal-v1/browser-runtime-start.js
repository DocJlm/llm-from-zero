async page => {
 page.__mistralGeneralAudit={errors:[],consoleErrors:[],consoleWarnings:[],failedRequests:[]};
 page.on('pageerror',e=>page.__mistralGeneralAudit.errors.push(String(e)));
 page.on('console',m=>{if(m.type()==='error')page.__mistralGeneralAudit.consoleErrors.push(m.text());if(m.type()==='warning')page.__mistralGeneralAudit.consoleWarnings.push(m.text())});
 page.on('requestfailed',r=>page.__mistralGeneralAudit.failedRequests.push({url:r.url(),reason:r.failure()?.errorText}));
 return {url:page.url(),auditStarted:true};
}
