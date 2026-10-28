async page => {
 page.__ministral3Audit={errors:[],consoleErrors:[],consoleWarnings:[],failedRequests:[]};
 page.on('pageerror',e=>page.__ministral3Audit.errors.push(String(e)));
 page.on('console',m=>{if(m.type()==='error')page.__ministral3Audit.consoleErrors.push(m.text());if(m.type()==='warning')page.__ministral3Audit.consoleWarnings.push(m.text())});
 page.on('requestfailed',r=>page.__ministral3Audit.failedRequests.push({url:r.url(),reason:r.failure()?.errorText}));
 return {url:page.url(),auditStarted:true};
}
