async page => {
  page.formalFlowQA={errors:[],console:[],failedRequests:[],badResponses:[]};
  page.on('pageerror',e=>page.formalFlowQA.errors.push(String(e)));
  page.on('console',m=>{if(['error','warning'].includes(m.type()))page.formalFlowQA.console.push({type:m.type(),text:m.text()})});
  page.on('requestfailed',r=>page.formalFlowQA.failedRequests.push({url:r.url(),failure:r.failure()}));
  page.on('response',r=>{if(r.status()>=400)page.formalFlowQA.badResponses.push({status:r.status(),url:r.url()})});
  await page.setViewportSize({width:1440,height:1000});
  await page.context().grantPermissions(['clipboard-read','clipboard-write'],{origin:'http://127.0.0.1:4186'});
  await page.goto('http://127.0.0.1:4186/llm-from-zero/zh-cn/course/16-multimodal/flow-matching');
  await page.waitForFunction(()=>document.querySelectorAll('[data-flow-mode]').length===6);
  await page.evaluate(()=>document.fonts.ready);
  return {url:page.url(),title:await page.title(),modes:await page.locator('[data-flow-mode]').evaluateAll(es=>es.map(e=>e.dataset.flowMode)),
    headerSnapshot:await page.getByRole('banner').ariaSnapshot(),pagerSnapshot:await page.getByRole('navigation',{name:'Pager',exact:true}).ariaSnapshot(),
    diagnostics:page.formalFlowQA};
}
