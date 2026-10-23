async page => {
 const a=page.__msaAudit;if(!a)throw new Error('audit absent');
 for(const k of ['interactions','responsive','visual','search','reading','code','download','links','backlinks','paperFormulas'])if(!a[k]?.passed)throw new Error('missing '+k);
 if(a.articles?.length!==3||!a.articles.every(x=>x.passed)||a.errors.length||a.console.length)throw new Error('page errors or articles');
 if(!a.tableFormula?.every(x=>x.passed)||a.tableFormula?.length!==1)throw new Error('table test');
 const unexpected=a.failedRequests.filter(x=>x.url!==a.download.url||x.failure?.errorText!=='net::ERR_ABORTED');if(unexpected.length)throw new Error(JSON.stringify(unexpected));
 return {passed:true,article_kinds:a.articles.map(x=>x.kind),interactions_states:a.interactions.states.length,interactions_values:a.interactions.states.reduce((n,x)=>n+Object.keys(x.actual).length,0),responsive_scenes:a.responsive.checks.length,viewport_capture_scenes:a.visual.states.length,search_ranks:a.search.queries.map(x=>x.rank),font:a.reading.computed,bookmark_before:a.reading.before.scrollY,bookmark_restored:a.reading.restored,crosslinks_clicked:a.links.results.length+a.backlinks.results.length,download:a.download,errors:a.errors,console:a.console,failed_requests:a.failedRequests,unexpected_failed_requests:unexpected};
}
