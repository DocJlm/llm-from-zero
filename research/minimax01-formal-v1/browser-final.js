async page => {
 const a=page.__mmAudit;if(!a)throw new Error('audit missing');
 const handed=a.failedRequests.filter(x=>x.url===a.download?.url&&x.failure?.errorText==='net::ERR_ABORTED'&&a.download.passed);
 const unexpected=a.failedRequests.filter(x=>!handed.includes(x));
 return {passed:!a.errors.length&&!a.console.length&&!unexpected.length,started:a.started,finished:new Date().toISOString(),errors:a.errors,console:a.console,failed_requests:a.failedRequests,download_handoffs:handed,unexpected_failed_requests:unexpected,
  scalar_passed:a.scalar?.passed,image_passed:a.image?.passed,article_kinds:a.articles?.map(x=>x.kind),reading_passed:a.reading?.passed,search_v1_passed:a.search?.passed,search_v2_passed:a.searchV2?.passed,download_passed:a.download?.passed,v2_passed:a.v2?.passed};
}
