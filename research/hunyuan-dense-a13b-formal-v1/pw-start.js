async page => {
 page.__hunyuanAudit={started:new Date().toISOString(),errors:[],console:[],failedRequests:[]}
 page.on('pageerror',e=>page.__hunyuanAudit.errors.push(String(e)))
 page.on('console',m=>{if(['error','warning'].includes(m.type()))page.__hunyuanAudit.console.push({type:m.type(),text:m.text()})})
 page.on('requestfailed',r=>page.__hunyuanAudit.failedRequests.push({url:r.url(),failure:r.failure()}))
 return {started:page.__hunyuanAudit.started,title:await page.title()}
}
