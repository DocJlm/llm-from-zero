async page => {
 page.__musicAudit={started:new Date().toISOString(),errors:[],console:[],failedRequests:[]}
 page.on('pageerror',e=>page.__musicAudit.errors.push(String(e)))
 page.on('console',m=>{if(['error','warning'].includes(m.type()))page.__musicAudit.console.push({type:m.type(),text:m.text()})})
 page.on('requestfailed',r=>page.__musicAudit.failedRequests.push({url:r.url(),failure:r.failure()}))
 return {started:page.__musicAudit.started}
}
