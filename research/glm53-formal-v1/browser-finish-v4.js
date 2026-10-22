async page => {
 const a=page.__glm53Audit,bad=a.responses.filter(r=>r.status>=400)
 const urls=new Set(a.downloads.filter(d=>d.passed).flatMap(d=>d.assets.filter(x=>x.url.endsWith('.zip')).map(x=>'http://127.0.0.1:4198/llm-from-zero'+x.url)))
 const downloadHandoffs=a.failedRequests.filter(r=>r.failure?.errorText==='net::ERR_ABORTED'&&urls.has(r.url))
 const unexpectedFailedRequests=a.failedRequests.filter(r=>!downloadHandoffs.includes(r))
 if(a.errors.length||a.console.length||bad.length||unexpectedFailedRequests.length)throw new Error('Runtime error '+JSON.stringify({errors:a.errors,console:a.console,bad,unexpectedFailedRequests}))
 if(!a.corrections?.passed||a.downloads.length!==1||!a.search?.passed||!a.headingRecapture?.passed)throw new Error('Missing targeted scope')
 return {passed:true,started:a.started,phase:a.phase,errors:a.errors,console:a.console,networkResponses:a.responses.length,downloadHandoffs,unexpectedFailedRequests,corrections:a.corrections,headingRecapture:a.headingRecapture,downloads:a.downloads,search:a.search,
 inheritedUnchangedCoverage:'browser-full-v2.json: all three interactions, six articles except two corrected text passages, 19 unchanged download assets, reading controls and figure viewer; v4 rechecks seven search queries and all six route loads'}
}
