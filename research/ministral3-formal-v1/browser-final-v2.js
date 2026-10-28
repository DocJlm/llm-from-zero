async page => {
 const a=page.__ministral3Audit,expected='http://127.0.0.1:4232/llm-from-zero/labs/shop-count/shop-count-v1.zip';
 const failed=a.failedRequests.filter(x=>!(x.url===expected&&x.reason==='net::ERR_ABORTED'));
 if(a.errors.length||a.consoleErrors.length||a.consoleWarnings.length||failed.length)throw Error(JSON.stringify(a));
 return {passed:true,audit:a,download_navigation_aborts:a.failedRequests.length,unexplained_failures:failed.length,prior_whole_book_warning_not_closed:true};
}
