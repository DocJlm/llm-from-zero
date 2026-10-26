async page => {
 const a=page.__stableAudit;if(!a)throw Error('missing audit');const bad=a.failed.filter(x=>!(x.failure?.errorText==='net::ERR_ABORTED'&&x.url.endsWith('stable-block-companion-v1.zip')));if(a.errors.length||a.console.length||a.badResponses.length||bad.length)throw Error(JSON.stringify(a));return {passed:true,unexpected_runtime_errors:0,expected_download_handoffs:a.failed.length,audit:a,url:page.url()};
}
