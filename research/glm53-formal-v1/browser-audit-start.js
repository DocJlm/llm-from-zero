async page => {
 page.__glm53Audit={started:new Date().toISOString(),errors:[],console:[],responses:[],failedRequests:[]}
 page.on('pageerror',e=>page.__glm53Audit.errors.push(String(e)))
 page.on('console',m=>{if(['error','warning'].includes(m.type()))page.__glm53Audit.console.push({type:m.type(),text:m.text()})})
 page.on('response',r=>{if(r.url().startsWith('http://127.0.0.1:4198/'))page.__glm53Audit.responses.push({url:r.url(),status:r.status()})})
 page.on('requestfailed',r=>page.__glm53Audit.failedRequests.push({url:r.url(),failure:r.failure()}))
 return {started:page.__glm53Audit.started}
}
