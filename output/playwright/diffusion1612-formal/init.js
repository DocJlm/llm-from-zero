async page => {
  page.formalDiffusionQA={errors:[],console:[],failedRequests:[],badResponses:[]};
  page.on('pageerror',e=>page.formalDiffusionQA.errors.push(String(e)));
  page.on('console',m=>{if(['error','warning'].includes(m.type()))page.formalDiffusionQA.console.push({type:m.type(),text:m.text()})});
  page.on('requestfailed',r=>page.formalDiffusionQA.failedRequests.push({url:r.url(),failure:r.failure()}));
  page.on('response',r=>{if(r.status()>=400)page.formalDiffusionQA.badResponses.push({status:r.status(),url:r.url()})});
  await page.setViewportSize({width:1440,height:1000});
  await page.context().grantPermissions(['clipboard-read','clipboard-write'],{origin:'http://127.0.0.1:4182'});
  await page.goto('http://127.0.0.1:4182/llm-from-zero/zh-cn/course/16-multimodal/image-diffusion');
  await page.waitForFunction(()=>document.querySelectorAll('[data-diffusion-mode]').length===7);
  return {url:page.url(),title:await page.title(),modes:await page.locator('[data-diffusion-mode]').evaluateAll(es=>es.map(e=>e.dataset.diffusionMode)),diagnostics:page.formalDiffusionQA};
}
