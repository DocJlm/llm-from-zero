async page => {
 const assert=(v,m)=>{if(!v)throw Error(m)},base='http://127.0.0.1:4218/llm-from-zero/zh-cn/',rows=[],screenshots=[];
 for(const slug of ['models/seed-oss','papers/seed-oss','labs/two-counter']){
  await page.goto(base+slug);await page.locator('.reading-toolbar').waitFor();
  if(slug==='models/seed-oss')await page.locator('[data-oss-shape]').waitFor();if(slug==='labs/two-counter')await page.locator('[data-oss-recovery]').waitFor();
  const meta=await page.evaluate(()=>{const ids=[...document.querySelectorAll('[id]')].map(x=>x.id);return {title:document.title,duplicate_ids:ids.filter((x,i)=>ids.indexOf(x)!==i),math_errors:document.querySelectorAll('.katex-error').length,controls:[...document.querySelectorAll('.branch-lab input,.branch-lab select')].map(el=>({type:el.type,hasLabel:el.labels?.length>0}))}});
  assert(meta.duplicate_ids.length===0&&meta.math_errors===0&&meta.controls.every(x=>x.hasLabel),'DOM '+slug);rows.push({slug,meta});
  for(const width of [390,1365])for(const dark of [false,true]){await page.setViewportSize({width,height:1000});await page.evaluate(v=>{document.documentElement.classList.toggle('dark',v);window.scrollTo(0,0)},dark);const file=`output/playwright/seed-oss-formal/intro-${slug.replace('/','-')}-${width}-${dark?'dark':'light'}.png`;await page.screenshot({path:file,animations:'disabled'});screenshots.push(file)}
  if(slug==='models/seed-oss')for(const width of [390,1365])for(const dark of [false,true]){await page.setViewportSize({width,height:1000});await page.evaluate(v=>document.documentElement.classList.toggle('dark',v),dark);const file=`output/playwright/seed-oss-formal/widget-shape-${width}-${dark?'dark':'light'}.png`;await page.locator('[data-oss-shape]').screenshot({path:file,animations:'disabled'});screenshots.push(file)}
 }
 const audit=page.__ossAudit;assert(audit.errors.length===0&&audit.console.length===0&&audit.badResponses.length===0,'runtimeerrors');
 assert(audit.failed.length===4&&audit.failed.every(r=>r.failure.errorText==='net::ERR_ABORTED'&&r.url.endsWith('.zip')),'onlyfourdownloadhandoffs');
 return {passed:true,rows,screenshots,audit,unexpected_errors:0,expected_download_handoffs:4};
}
