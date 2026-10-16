async page => {
 page.asrQA={errors:[],warnings:[],badResponses:[]};
 page.on('pageerror',e=>page.asrQA.errors.push(String(e)));
 page.on('console',m=>{if(['error','warning'].includes(m.type()))page.asrQA.warnings.push(m.text());});
 page.on('response',r=>{if(r.status()>=400)page.asrQA.badResponses.push({url:r.url(),status:r.status()});});
 await page.reload();await page.locator('.speech-lab').last().waitFor();await page.waitForTimeout(400);
 return {widgets:await page.locator('.speech-lab').count(),diagnostics:page.asrQA};
}
