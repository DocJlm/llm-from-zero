async page => {
 const assert=(ok,m)=>{if(!ok)throw Error(m)};
 await page.goto('http://127.0.0.1:4217/llm-from-zero/zh-cn/labs/warehouse-route');
 for(const selector of ['[data-warehouse-route]','[data-seed-advantage]','[data-seed-queue]'])await page.locator(selector).waitFor();
 const meta=await page.evaluate(()=>{const ids=[...document.querySelectorAll('[id]')].map(x=>x.id);return {title:document.title,
 duplicate_ids:ids.filter((x,i)=>ids.indexOf(x)!==i),math_errors:document.querySelectorAll('.katex-error').length,
 widgets:document.querySelectorAll('[data-warehouse-route],[data-seed-advantage],[data-seed-queue]').length,
 controls:[...document.querySelectorAll('.branch-lab input,.branch-lab select,.branch-lab textarea')].map(el=>({type:el.type,hasLabel:el.labels?.length>0}))}});
 assert(meta.duplicate_ids.length===0&&meta.math_errors===0&&meta.widgets===3&&meta.controls.every(e=>e.hasLabel),'final DOM');
 const audit=page.__seedAudit;assert(audit.errors.length===0&&audit.badResponses.length===0&&audit.console.length===0,'browser errors');
 assert(audit.failed.length===4&&audit.failed.every(r=>r.failure.errorText==='net::ERR_ABORTED'&&r.url.endsWith('.zip')),'only download handoffs');
 return {passed:true,meta,audit,unexpected_runtime_or_network_errors:0,expected_download_handoffs:4};
}
