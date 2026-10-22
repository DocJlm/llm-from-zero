async page => {
 page.__glmnextAudit={started:new Date().toISOString(),errors:[],console:[],responses:[],failedRequests:[]}
 page.on('pageerror',e=>page.__glmnextAudit.errors.push(String(e)))
 page.on('console',m=>{if(['error','warning'].includes(m.type()))page.__glmnextAudit.console.push({type:m.type(),text:m.text()})})
 page.on('response',r=>{if(r.url().startsWith('http://127.0.0.1:4198/'))page.__glmnextAudit.responses.push({url:r.url(),status:r.status()})})
 page.on('requestfailed',r=>page.__glmnextAudit.failedRequests.push({url:r.url(),failure:r.failure()}))
 return {started:page.__glmnextAudit.started}
}
