async page => {
 page.__mmAudit={started:new Date().toISOString(),errors:[],console:[],failedRequests:[]}
 page.on('pageerror',e=>page.__mmAudit.errors.push(String(e)))
 page.on('console',m=>{if(['error','warning'].includes(m.type()))page.__mmAudit.console.push({type:m.type(),text:m.text()})})
 page.on('requestfailed',r=>page.__mmAudit.failedRequests.push({url:r.url(),failure:r.failure()}))
 return {started:page.__mmAudit.started}
}
