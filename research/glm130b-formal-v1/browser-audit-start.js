async page => {
 page.__glmAudit={started:new Date().toISOString(),errors:[],console:[],responses:[],failedRequests:[]}
 page.on('pageerror',e=>page.__glmAudit.errors.push(String(e)))
 page.on('console',m=>{if(['error','warning'].includes(m.type()))page.__glmAudit.console.push({type:m.type(),text:m.text()})})
 page.on('response',r=>{if(r.url().startsWith('http://127.0.0.1:4198/'))page.__glmAudit.responses.push({url:r.url(),status:r.status()})})
 page.on('requestfailed',r=>page.__glmAudit.failedRequests.push({url:r.url(),failure:r.failure()}))
 return {started:page.__glmAudit.started}
}
