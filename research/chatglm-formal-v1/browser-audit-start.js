async page => {
 page.__contextAudit={started:new Date().toISOString(),errors:[],console:[],responses:[],failedRequests:[]}
 page.on('pageerror',e=>page.__contextAudit.errors.push(String(e)))
 page.on('console',m=>{if(['error','warning'].includes(m.type()))page.__contextAudit.console.push({type:m.type(),text:m.text()})})
 page.on('response',r=>{if(r.url().startsWith('http://127.0.0.1:4198/'))page.__contextAudit.responses.push({url:r.url(),status:r.status()})})
 page.on('requestfailed',r=>page.__contextAudit.failedRequests.push({url:r.url(),failure:r.failure()}))
 return {started:page.__contextAudit.started}
}
