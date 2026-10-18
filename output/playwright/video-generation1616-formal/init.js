async page => {
  page.videoFormalQA={errors:[],console:[],failedRequests:[],badResponses:[]};
  page.on('pageerror',e=>page.videoFormalQA.errors.push(String(e)));
  page.on('console',m=>{if(['error','warning'].includes(m.type()))page.videoFormalQA.console.push({type:m.type(),text:m.text()})});
  page.on('requestfailed',r=>page.videoFormalQA.failedRequests.push({url:r.url(),failure:r.failure()}));
  page.on('response',r=>{if(r.status()>=400)page.videoFormalQA.badResponses.push({status:r.status(),url:r.url()})});
  await page.setViewportSize({width:1440,height:1000});
  await page.goto('http://127.0.0.1:4187/llm-from-zero/zh-cn/course/16-multimodal/video-generation');
  await page.waitForFunction(()=>document.querySelectorAll('[data-video-generation-mode]').length===6);
  await page.evaluate(()=>document.fonts.ready);
  return {passed:Object.values(page.videoFormalQA).every(a=>!a.length),url:page.url(),title:await page.title(),
    modes:await page.locator('[data-video-generation-mode]').evaluateAll(es=>es.map(e=>e.dataset.videoGenerationMode)),
    header:await page.getByRole('banner').ariaSnapshot(),toolbar:await page.locator('.reading-toolbar').ariaSnapshot(),
    pager:await page.getByRole('navigation',{name:'Pager',exact:true}).ariaSnapshot(),
    related:await page.getByRole('navigation',{name:'相关讲解与实验',exact:true}).ariaSnapshot(),
    widget:await page.locator('[data-video-generation-mode="joint"]').ariaSnapshot(),
    counts:await page.locator('.vp-doc').evaluate(e=>({h2:e.querySelectorAll('h2').length,h3:e.querySelectorAll('h3').length,math:e.querySelectorAll('.katex').length,mathErrors:e.querySelectorAll('.katex-error').length,details:e.querySelectorAll('details').length})),
    diagnostics:page.videoFormalQA};
}
