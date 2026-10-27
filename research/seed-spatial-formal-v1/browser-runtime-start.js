async page => {
 page.__seedSpatialAudit={errors:[],consoleErrors:[],consoleWarnings:[],failedRequests:[]};
 page.on('pageerror',e=>page.__seedSpatialAudit.errors.push(String(e)));
 page.on('console',m=>{if(m.type()==='error')page.__seedSpatialAudit.consoleErrors.push(m.text());if(m.type()==='warning')page.__seedSpatialAudit.consoleWarnings.push(m.text())});
 page.on('requestfailed',r=>page.__seedSpatialAudit.failedRequests.push({url:r.url(),reason:r.failure()?.errorText}));
 return {url:page.url(),auditStarted:true};
}
