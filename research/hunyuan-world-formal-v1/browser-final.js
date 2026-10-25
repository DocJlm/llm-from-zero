async page => {
 const assert=(ok,m)=>{if(!ok)throw Error(m)};
 await page.goto('http://127.0.0.1:4215/llm-from-zero/zh-cn/labs/doorway-world');
 await page.locator('[data-control="hidden-camera"]').waitFor();await page.locator('[data-control="world-variant"]').waitFor();
 await page.waitForFunction(()=>[...document.querySelectorAll('.branch-lab img')].length===5&&[...document.querySelectorAll('.branch-lab img')].every(im=>im.complete&&im.naturalWidth===96&&!im.classList.contains('pending')));
 const meta=await page.evaluate(()=>{const ids=[...document.querySelectorAll('[id]')].map(x=>x.id);return {title:document.title,duplicate_ids:ids.filter((x,i)=>ids.indexOf(x)!==i),alerts:[...document.querySelectorAll('.branch-lab [role="alert"]')].map(x=>x.textContent),images:[...document.querySelectorAll('.branch-lab img')].map(x=>({width:x.naturalWidth,height:x.naturalHeight,alt:x.alt})),math_errors:document.querySelectorAll('.katex-error').length}});
 assert(meta.duplicate_ids.length===0&&meta.alerts.length===0&&meta.math_errors===0,'final DOM');assert(meta.images.every(i=>i.width===96&&i.height===64&&i.alt.length>10),'final images');
 const audit=page.__worldAudit;assert(audit.errors.length===0,'runtime exception');assert(audit.badResponses.length===2&&audit.badResponses.every(r=>r.status===503&&r.url.endsWith('/interactive/index.json')),'only injected index failures');
 assert(audit.failed.length===3&&audit.failed.filter(r=>r.failure.errorText==='net::ERR_ABORTED'&&r.url.endsWith('.zip')).length===2&&audit.failed.filter(r=>r.failure.errorText==='net::ERR_FAILED'&&r.url.endsWith('/truth0/C1.png')).length===1,'only download handoffs and injected image failure');
 assert(audit.console.length===3&&audit.console.filter(s=>s.includes('503')).length===2&&audit.console.filter(s=>s.includes('net::ERR_FAILED')).length===1,'expected fault console');
 return {passed:true,meta,audit,unexpected_runtime_or_network_errors:0,expected_download_handoffs:2,intentional_index503:2,intentional_image_failure:1};
}
