async page => {
 const a=page.__glm53Audit
 const bad=a.responses.filter(r=>r.status>=400)
 const downloadedURLs=new Set(a.downloads.filter(d=>d.passed).flatMap(d=>d.assets.filter(x=>x.url.endsWith('.zip')).map(x=>'http://127.0.0.1:4198/llm-from-zero'+x.url)))
 const downloadHandoffs=a.failedRequests.filter(r=>r.failure?.errorText==='net::ERR_ABORTED'&&downloadedURLs.has(r.url))
 const unexpectedFailedRequests=a.failedRequests.filter(r=>!downloadHandoffs.includes(r))
 if(a.errors.length||a.console.length||bad.length||unexpectedFailedRequests.length)throw new Error('runtime audit not clean '+JSON.stringify({errors:a.errors,console:a.console,bad,failed:unexpectedFailedRequests}))
 if(a.interactions.length!==3||a.articles.length!==6||a.downloads.length!==3||!a.search?.passed||!a.reading?.passed||!a.figure?.passed)throw new Error('missing browser scope')
 return {passed:true,started:a.started,phase:a.phase,errors:a.errors,console:a.console,networkResponses:a.responses.length,
  failedRequests:a.failedRequests,downloadHandoffs,unexpectedFailedRequests,interactions:a.interactions,articles:a.articles,downloads:a.downloads,search:a.search,reading:a.reading,figure:a.figure}
}
