async page => {
 const assert=(ok,m)=>{if(!ok)throw Error(m)};
 await page.goto('http://127.0.0.1:4216/llm-from-zero/zh-cn/labs/reservation-translation');
 for(const kind of ['contract','kl','packed'])await page.locator('[data-translation-'+kind+']').waitFor();
 const meta=await page.evaluate(()=>{const ids=[...document.querySelectorAll('[id]')].map(x=>x.id);return {title:document.title,duplicate_ids:ids.filter((x,i)=>ids.indexOf(x)!==i),math_errors:document.querySelectorAll('.katex-error').length,widgets:document.querySelectorAll('[data-translation-contract],[data-translation-kl],[data-translation-packed]').length,controls:[...document.querySelectorAll('.branch-lab input,.branch-lab select')].map(el=>({type:el.type,hasLabel:el.labels?.length>0}))}});
 assert(meta.duplicate_ids.length===0&&meta.math_errors===0&&meta.widgets===3&&meta.controls.every(e=>e.hasLabel),'final DOM');
 const audit=page.__mtAudit;assert(audit.errors.length===0&&audit.badResponses.length===0&&audit.console.length===0,'browser errors');
 assert(audit.failed.length===3&&audit.failed.every(r=>r.failure.errorText==='net::ERR_ABORTED'&&r.url.endsWith('.zip')),'only download handoffs');
 return {passed:true,meta,audit,unexpected_runtime_or_network_errors:0,expected_download_handoffs:3};
}
