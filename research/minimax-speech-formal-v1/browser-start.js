async page => {
 page.__speechAudit={started:new Date().toISOString(),errors:[],console:[],failedRequests:[]}
 page.on('pageerror',e=>page.__speechAudit.errors.push(String(e)))
 page.on('console',m=>{if(['error','warning'].includes(m.type()))page.__speechAudit.console.push({type:m.type(),text:m.text()})})
 page.on('requestfailed',r=>page.__speechAudit.failedRequests.push({url:r.url(),failure:r.failure()}))
 return {started:page.__speechAudit.started}
}
