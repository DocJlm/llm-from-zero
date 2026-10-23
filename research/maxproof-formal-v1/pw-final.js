async page => {
 const a=page.__maxproofAudit;if(!a)throw Error('Missing audit')
 const allowed='http://127.0.0.1:4205/llm-from-zero/labs/144-proof-population/proof-population-v1.zip'
 const unexpected=a.failedRequests.filter(r=>r.url!==allowed||r.failure?.errorText!=='net::ERR_ABORTED')
 if(a.errors.length||a.console.length||unexpected.length)throw Error(JSON.stringify(a))
 return {passed:true,started:a.started,url:page.url(),errors:a.errors,console:a.console,failed_requests:a.failedRequests,unexpected_failed_requests:unexpected,harness_errors:a.harnessErrors,code:a.code}
}
