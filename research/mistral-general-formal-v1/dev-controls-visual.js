async page => {
 await page.goto('http://127.0.0.1:4235/llm-from-zero/zh-cn/labs/revision-ledger');await page.locator('[data-revision-ledger]').waitFor();await page.locator('.reading-toolbar').waitFor();
 await page.getByRole('button',{name:'阅读设置',exact:true}).click();await page.locator('#reading-preferences input[min="16"]').focus();await page.keyboard.press('End');await page.keyboard.press('Escape');
 await page.locator('[data-ledger-cancel="1"]').check();await page.locator('[data-ledger-cancel="3"]').check();
 await page.setViewportSize({width:390,height:900});await page.evaluate(()=>document.documentElement.classList.add('dark'));await page.waitForTimeout(650);
 const scroll=page.locator('[data-revision-ledger] .mg-scroll');await scroll.evaluate(e=>{e.scrollLeft=80;window.scrollTo({top:e.getBoundingClientRect().top+scrollY-120,behavior:'instant'})});await page.waitForTimeout(300);
 const path='output/playwright/mistral-general-formal-v1/dev-controls-390-dark.png';await page.screenshot({path,animations:'disabled'});
 const result=await page.locator('[data-ledger-rule="reference"] .mg-answer-tokens').evaluate(e=>({text:e.textContent,font:getComputedStyle(e).fontSize,whiteSpace:getComputedStyle(e).whiteSpace,value:document.querySelector('[data-ledger-step]').value,max:document.querySelector('[data-ledger-step]').max,document:document.documentElement.scrollWidth}));
 if(result.text!=='UNKNOWN / R5'||result.font!=='19.8px'||result.whiteSpace!=='nowrap'||result.value!=='6'||result.max!=='6'||result.document!==390)throw Error(JSON.stringify(result));
 return {passed:true,path,result,development_only:true};
}
