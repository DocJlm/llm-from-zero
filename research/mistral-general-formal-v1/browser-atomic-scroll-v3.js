async page => {
 const assert=(v,m)=>{if(!v)throw Error(m)};
 await page.goto('http://127.0.0.1:4234/llm-from-zero/zh-cn/labs/revision-ledger');await page.locator('[data-revision-ledger]').waitFor();await page.waitForLoadState('networkidle');await page.waitForTimeout(1100);
 await page.locator('[data-ledger-cancel="1"]').check();await page.locator('[data-ledger-cancel="3"]').check();await page.setViewportSize({width:390,height:900});await page.evaluate(()=>document.documentElement.classList.add('dark'));await page.waitForTimeout(600);
 const region=page.locator('[data-revision-ledger] .mg-scroll');await region.evaluate(e=>{e.scrollLeft=0;window.scrollTo({top:e.getBoundingClientRect().top+scrollY-120,behavior:'instant'})});await region.focus();
 for(let i=0;i<12;i++)await page.keyboard.press('ArrowRight');await page.waitForTimeout(200);const keyboard=await region.evaluate(e=>e.scrollLeft);assert(keyboard>0,'keyboard horizontal scroll');
 await region.evaluate(e=>e.scrollLeft=0);await region.hover();await page.mouse.wheel(300,0);await page.waitForTimeout(200);const wheel=await region.evaluate(e=>e.scrollLeft);assert(wheel>0,'wheel horizontal scroll');
 await region.evaluate(e=>e.scrollLeft=e.scrollWidth);const data=await region.evaluate(e=>({max:e.scrollWidth-e.clientWidth,left:e.scrollLeft,document:document.documentElement.scrollWidth,answerCell:e.querySelector('.mg-answer-tokens').textContent,font:getComputedStyle(e.querySelector('.mg-answer-tokens')).fontSize}));assert(data.document===390&&data.font==='19.8px','containment and reader font');
 const path='output/playwright/mistral-general-formal-v1/production-v3/details/ledger-output-right-390-dark.png';await page.screenshot({path,animations:'disabled'});
 return {passed:true,keyboard,wheel,data,path,audit:page.__mistralGeneralAudit};
}
