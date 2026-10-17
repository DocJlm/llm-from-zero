async page => {
  page.formalLatentQA={errors:[],console:[],failedRequests:[],badResponses:[]};
  page.on('pageerror',e=>page.formalLatentQA.errors.push(String(e)));
  page.on('console',m=>{if(['error','warning'].includes(m.type()))page.formalLatentQA.console.push({type:m.type(),text:m.text()})});
  page.on('requestfailed',r=>page.formalLatentQA.failedRequests.push({url:r.url(),failure:r.failure()}));
  page.on('response',r=>{if(r.status()>=400)page.formalLatentQA.badResponses.push({status:r.status(),url:r.url()})});
  await page.setViewportSize({width:1440,height:1000});
  await page.context().grantPermissions(['clipboard-read','clipboard-write'],{origin:'http://127.0.0.1:4183'});
  await page.goto('http://127.0.0.1:4183/llm-from-zero/zh-cn/course/16-multimodal/latent-image-generation');
  await page.waitForFunction(()=>document.querySelectorAll('[data-latent-mode]').length===6);
  return {url:page.url(),title:await page.title(),modes:await page.locator('[data-latent-mode]').evaluateAll(es=>es.map(e=>e.dataset.latentMode)),diagnostics:page.formalLatentQA};
}
