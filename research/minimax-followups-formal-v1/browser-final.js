async page => {
 const a=page.__mmAudit;if(!a)throw new Error('audit absent');
 for(const k of ['interactions','responsive','search','reading','code','download','links'])if(!a[k]?.passed)throw new Error('missing audit '+k);
 if(a.articles?.length!==2||!a.articles.every(x=>x.passed)||a.errors.length||a.console.length)throw new Error('page errors or article missing');
 const unexpected=a.failedRequests.filter(x=>!x.url.endsWith('/workflow-selection-v1.zip')||x.failure?.errorText!=='net::ERR_ABORTED');if(unexpected.length)throw new Error(JSON.stringify(unexpected));
 return {passed:true,article_kinds:a.articles.map(x=>x.kind),interactions_states:a.interactions.states.length,interactions_values:a.interactions.states.reduce((n,x)=>n+Object.keys(x.actual).length,0),responsive_scenes:a.responsive.checks.length,search_ranks:a.search.queries.map(x=>x.rank),font:a.reading.computed,bookmark_restored:a.reading.restored,download:a.download,errors:a.errors,console:a.console,failed_requests:a.failedRequests,unexpected_failed_requests:unexpected};
}
