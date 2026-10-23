async page => {
 page.__maxproofAudit={started:new Date().toISOString(),errors:[],console:[],failedRequests:[]}
 page.on('pageerror',e=>page.__maxproofAudit.errors.push(String(e)))
 page.on('console',m=>{if(['error','warning'].includes(m.type()))page.__maxproofAudit.console.push({type:m.type(),text:m.text()})})
 page.on('requestfailed',r=>page.__maxproofAudit.failedRequests.push({url:r.url(),failure:r.failure()}))
 return {started:page.__maxproofAudit.started,title:await page.title()}
}
