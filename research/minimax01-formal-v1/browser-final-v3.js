async page => {
 const a=page.__mmAudit;if(!a)throw new Error('missing audit');
 return {passed:!a.errors.length&&!a.console.length&&!a.failedRequests.length&&a.codesV3?.passed&&a.searchV3?.passed,errors:a.errors,console:a.console,failed_requests:a.failedRequests,code_passed:a.codesV3?.passed,search_passed:a.searchV3?.passed,started:a.started,finished:new Date().toISOString()};
}
