async page=>{
 const screenshots=[],rows=[];await page.goto('http://127.0.0.1:4221/llm-from-zero/zh-cn/papers/seed-diffusion');await page.waitForFunction(()=>!!document.querySelector('#app')?.__vue_app__);const widget=page.locator('[data-seed-code-diffusion]');await widget.waitFor();await page.waitForTimeout(700);
 await page.setViewportSize({width:1365,height:1600});await page.evaluate(()=>document.documentElement.classList.add('dark'));await page.waitForTimeout(400);
 await page.evaluate(()=>{const e=document.querySelector('[data-seed-code-diffusion]');scrollTo({top:e.getBoundingClientRect().top+scrollY-120,behavior:'instant'})});await page.waitForTimeout(100);
 rows.push(await widget.evaluate(e=>({viewport:innerHeight,top:e.getBoundingClientRect().top,bottom:e.getBoundingClientRect().bottom,scrollY})));const desktop='output/playwright/seed-code-formal-v1/final-diffusion-desktop-stable.png';await page.screenshot({path:desktop,animations:'disabled'});screenshots.push(desktop);
 await page.setViewportSize({width:390,height:900});await page.evaluate(()=>document.documentElement.classList.remove('dark'));await page.waitForTimeout(400);
 const side=await page.locator('.VPSidebar').evaluate(e=>({right:e.getBoundingClientRect().right,class:e.className}));if(side.right>1)throw Error('Sidebar unexpectedly visible '+JSON.stringify(side));
 await page.evaluate(()=>{const e=document.querySelector('[data-seed-code-diffusion] h4');scrollTo({top:e.getBoundingClientRect().top+scrollY-120,behavior:'instant'})});await page.waitForTimeout(100);
 const mobile='output/playwright/seed-code-formal-v1/final-cost-mobile-stable.png';await page.screenshot({path:mobile,animations:'disabled'});screenshots.push(mobile);
 rows.push({mobile_sidebar:side});const audit=page.__codeAuditV2;if(audit.errors.length||audit.console.length||audit.badResponses.length)throw Error(JSON.stringify(audit));return {passed:true,rows,screenshots,audit};
}
