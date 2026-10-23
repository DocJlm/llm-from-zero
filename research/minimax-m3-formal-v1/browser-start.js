async page => {
 page.__msaAudit={started:new Date().toISOString(),errors:[],console:[],failedRequests:[]}
 page.on('pageerror',e=>page.__msaAudit.errors.push(String(e)))
 page.on('console',m=>{if(['error','warning'].includes(m.type()))page.__msaAudit.console.push({type:m.type(),text:m.text()})})
 page.on('requestfailed',r=>page.__msaAudit.failedRequests.push({url:r.url(),failure:r.failure()}))
 return {started:page.__msaAudit.started}
}
