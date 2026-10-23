async page => {
 const a=page.__h3Audit;if(!a)throw new Error('audit absent');
 for(const k of ['interactions','responsive','search','reading','code','download','links','visual','material'])if(!a[k]?.passed)throw new Error('missing '+k);
 if(a.articles?.length!==2||!a.articles.every(x=>x.passed)||a.errors.length||a.console.length)throw new Error('page errors or articles');
 const unexpected=a.failedRequests.filter(x=>x.url!==a.download.url||x.failure?.errorText!=='net::ERR_ABORTED');if(unexpected.length)throw new Error(JSON.stringify(unexpected));
 return {passed:true,article_kinds:a.articles.map(x=>x.kind),layout_states:a.interactions.layout_states,budget_states:a.interactions.budgets.length,invalid_inputs:a.interactions.invalid_inputs,keyboard_schedule_states:a.interactions.keyboard_schedule_states.length,responsive_scenes:a.responsive.checks.length,extra_visual_scenes:a.visual.states.length,material_capture:a.material,search_ranks:a.search.queries.map(x=>x.rank),font:a.reading.computed,bookmark_before:a.reading.before.scrollY,bookmark_restored:a.reading.restored,crosslinks_clicked:a.links.results.length,copied_command_blocks:a.code.checks.length,download:a.download,errors:a.errors,console:a.console,failed_requests:a.failedRequests,unexpected_failed_requests:unexpected};
}
