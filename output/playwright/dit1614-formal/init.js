async page => {
  page.formalDitQA={errors:[],console:[],failedRequests:[],badResponses:[]};
  page.on('pageerror',e=>page.formalDitQA.errors.push(String(e)));
  page.on('console',m=>{if(['error','warning'].includes(m.type()))page.formalDitQA.console.push({type:m.type(),text:m.text()})});
  page.on('requestfailed',r=>page.formalDitQA.failedRequests.push({url:r.url(),failure:r.failure()}));
  page.on('response',r=>{if(r.status()>=400)page.formalDitQA.badResponses.push({status:r.status(),url:r.url()})});
  await page.setViewportSize({width:1440,height:1000});
  await page.context().grantPermissions(['clipboard-read','clipboard-write'],{origin:'http://127.0.0.1:4184'});
  await page.goto('http://127.0.0.1:4184/llm-from-zero/zh-cn/course/16-multimodal/diffusion-transformer');
  await page.waitForFunction(()=>document.querySelectorAll('[data-dit-mode]').length===6);
  return {url:page.url(),title:await page.title(),modes:await page.locator('[data-dit-mode]').evaluateAll(es=>es.map(e=>e.dataset.ditMode)),diagnostics:page.formalDitQA};
}
