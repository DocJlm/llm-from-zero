async page => {
 page.__colaAudit={errors:[],consoleErrors:[],failedRequests:[]};
 page.on('pageerror',e=>page.__colaAudit.errors.push(String(e)));
 page.on('console',m=>{if(m.type()==='error')page.__colaAudit.consoleErrors.push(m.text())});
 page.on('requestfailed',r=>page.__colaAudit.failedRequests.push({url:r.url(),reason:r.failure()?.errorText}));
 await page.goto('http://127.0.0.1:4223/llm-from-zero/zh-cn/papers/cola');
 await page.locator('[data-cola-probability]').waitFor();await page.locator('[data-cola-block]').waitFor();
 return {url:page.url(),title:await page.title(),widgets:await page.locator('.cola-lab').count(),audit:page.__colaAudit};
}
