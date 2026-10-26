async page => {
 const assert=(v,m)=>{if(!v)throw Error(m)},base='http://127.0.0.1:4219/llm-from-zero/zh-cn/',rows=[],screenshots=[];
 for(const [slug,selector,short]of [['models/seed-adaptive','[data-adaptive-choice]','choice'],['papers/seed-adaptive','[data-belief-evidence]','belief'],['labs/belief-query','[data-belief-budget]','budget']]){
  await page.goto(base+slug);await page.locator('.reading-toolbar').waitFor();await page.locator(selector).waitFor();
  const meta=await page.evaluate(()=>{const ids=[...document.querySelectorAll('[id]')].map(x=>x.id);return {title:document.title,duplicate_ids:ids.filter((x,i)=>ids.indexOf(x)!==i),math_errors:document.querySelectorAll('.katex-error').length,controls:[...document.querySelectorAll('.adaptive-lab input,.adaptive-lab select')].map(e=>({type:e.type,hasLabel:e.labels?.length>0}))}});
  assert(meta.duplicate_ids.length===0&&meta.math_errors===0&&meta.controls.every(x=>x.hasLabel),'DOM '+slug);rows.push({slug,meta});
  for(const width of [390,1365])for(const dark of [false,true]){
   await page.setViewportSize({width,height:1000});await page.evaluate(v=>{document.documentElement.classList.toggle('dark',v);window.scrollTo(0,0)},dark);
   const intro=`output/playwright/seed-adaptive-formal-v2/intro-${slug.replace('/','-')}-${width}-${dark?'dark':'light'}.png`;await page.screenshot({path:intro,animations:'disabled'});screenshots.push(intro);
   const widget=`output/playwright/seed-adaptive-formal-v2/widget-${short}-${width}-${dark?'dark':'light'}.png`;await page.locator(selector).screenshot({path:widget,animations:'disabled'});screenshots.push(widget);
  }
 }
 const audit=page.__adaptiveAudit;assert(audit.errors.length===0&&audit.console.length===0&&audit.badResponses.length===0,'runtime errors');
 const expected=audit.failed.filter(x=>x.failure?.errorText==='net::ERR_ABORTED'&&x.url.endsWith('belief-query-reference-v1.zip'));
 assert(expected.length===audit.failed.length,'unexpected request failures');
 return {passed:true,rows,screenshots,audit,unexpected_errors:0,expected_download_handoffs:expected.length};
}
