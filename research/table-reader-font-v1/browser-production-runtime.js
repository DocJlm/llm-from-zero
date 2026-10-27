async page => {
 page.__tableFontAudit={errors:[],consoleErrors:[],consoleWarnings:[],failedRequests:[]};
 page.on('pageerror',e=>page.__tableFontAudit.errors.push({url:page.url(),message:String(e)}));
 page.on('console',m=>{if(m.type()==='error')page.__tableFontAudit.consoleErrors.push({url:page.url(),message:m.text()});if(m.type()==='warning')page.__tableFontAudit.consoleWarnings.push({url:page.url(),message:m.text()})});
 page.on('requestfailed',r=>page.__tableFontAudit.failedRequests.push({page:page.url(),url:r.url(),reason:r.failure()?.errorText}));
 return {url:page.url(),auditStarted:true};
}
