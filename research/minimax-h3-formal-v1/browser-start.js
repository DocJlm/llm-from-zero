async page => {
 page.__h3Audit={started:new Date().toISOString(),errors:[],console:[],failedRequests:[]}
 page.on('pageerror',e=>page.__h3Audit.errors.push(String(e)))
 page.on('console',m=>{if(['error','warning'].includes(m.type()))page.__h3Audit.console.push({type:m.type(),text:m.text()})})
 page.on('requestfailed',r=>page.__h3Audit.failedRequests.push({url:r.url(),failure:r.failure()}))
 return {started:page.__h3Audit.started}
}
