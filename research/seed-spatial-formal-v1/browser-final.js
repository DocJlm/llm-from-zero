async page => {
 const a=page.__seedSpatialAudit;
 const expectedDownload='http://127.0.0.1:4230/llm-from-zero/labs/seed-spatial/seed-spatial-v1.zip';
 const unexplained=a.failedRequests.filter(x=>!(x.url===expectedDownload&&x.reason==='net::ERR_ABORTED'));
 if(a.errors.length||a.consoleErrors.length||a.consoleWarnings.length||unexplained.length)throw Error(JSON.stringify(a));
 return {passed:true,audit:a,download_navigation_aborts:a.failedRequests.length,unexplained_failures:unexplained.length,prior_whole_book_warning_not_closed:true};
}
