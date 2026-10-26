async page => {
 const audit=page.__seedVideoAudit;
 if(audit.errors.length||audit.consoleErrors.length||audit.consoleWarnings.length)throw Error(JSON.stringify(audit));
 const downloads=audit.failedRequests.filter(x=>x.reason==='net::ERR_ABORTED'&&x.url==='http://127.0.0.1:4227/llm-from-zero/labs/seed-video/seed-video-v1.zip');
 if(downloads.length!==audit.failedRequests.length)throw Error('Unexpected request failure '+JSON.stringify(audit.failedRequests));
 return {passed:true,audit,expected_download_aborts:downloads.length,unexplained_failures:0,prior_whole_book_hydration_warning_still_open:true};
}
