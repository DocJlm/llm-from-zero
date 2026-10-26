async page=>{
 const screenshots=[];await page.goto('http://127.0.0.1:4221/llm-from-zero/zh-cn/papers/seed-diffusion');const widget=page.locator('[data-seed-code-diffusion]');await widget.waitFor();
 await page.setViewportSize({width:1365,height:1600});await page.evaluate(()=>{document.documentElement.classList.add('dark');const e=document.querySelector('[data-seed-code-diffusion]');scrollTo(0,e.getBoundingClientRect().top+scrollY-120)});
 const desktop='output/playwright/seed-code-formal-v1/final-diffusion-desktop-clean.png';await widget.screenshot({path:desktop});screenshots.push(desktop);
 await page.setViewportSize({width:390,height:900});await page.evaluate(()=>{document.documentElement.classList.remove('dark');const e=document.querySelector('[data-seed-code-diffusion] h4');scrollTo(0,e.getBoundingClientRect().top+scrollY-120)});
 const mobile='output/playwright/seed-code-formal-v1/final-cost-mobile.png';await page.screenshot({path:mobile});screenshots.push(mobile);
 const audit=page.__codeAuditV2;if(audit.errors.length||audit.console.length||audit.badResponses.length)throw Error(JSON.stringify(audit));
 return {passed:true,screenshots,scope:'Tall desktop viewport avoids fixed navbar overlap in element screenshot; mobile viewport shows cost controls in normal reading position',audit};
}
