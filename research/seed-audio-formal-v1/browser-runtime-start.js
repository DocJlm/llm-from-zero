async page => {
 page.__seedAudioAudit={errors:[],consoleErrors:[],consoleWarnings:[],failedRequests:[]};
 page.on('pageerror',e=>page.__seedAudioAudit.errors.push(String(e)));
 page.on('console',m=>{if(m.type()==='error')page.__seedAudioAudit.consoleErrors.push(m.text());if(m.type()==='warning')page.__seedAudioAudit.consoleWarnings.push(m.text())});
 page.on('requestfailed',r=>page.__seedAudioAudit.failedRequests.push({url:r.url(),reason:r.failure()?.errorText}));
 return {url:page.url(),auditStarted:true};
}
