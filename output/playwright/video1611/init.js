async page => {
  page.videoQA = { errors: [], warnings: [], badResponses: [] };
  page.on('pageerror',e=>page.videoQA.errors.push(String(e)));
  page.on('console',m=>{if(['warning','error'].includes(m.type()))page.videoQA.warnings.push({type:m.type(),text:m.text()})});
  page.on('response',r=>{if(r.status()>=400)page.videoQA.badResponses.push({status:r.status(),url:r.url()})});
  await page.setViewportSize({width:1440,height:1000});
  await page.context().grantPermissions(['clipboard-read','clipboard-write'],{origin:'http://127.0.0.1:4181'});
  await page.goto('http://127.0.0.1:4181/llm-from-zero/zh-cn/course/16-multimodal/video-time-evidence');
  await page.waitForFunction(()=>document.querySelectorAll('[data-video-mode]').length===7);
  return {url:page.url(),modes:await page.locator('[data-video-mode]').evaluateAll(es=>es.map(e=>e.dataset.videoMode)),diagnostics:page.videoQA};
}
