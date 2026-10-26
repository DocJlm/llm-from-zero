async page => {
 const base='http://127.0.0.1:4223/llm-from-zero/zh-cn/';await page.setViewportSize({width:320,height:900});await page.goto(base+'models/seed-continuous');await page.locator('.reading-toolbar').waitFor();await page.waitForTimeout(900);
 await page.getByRole('button',{name:'阅读设置',exact:true}).click();await page.locator('#reading-preferences input[min="16"]').focus();await page.locator('#reading-preferences input[min="16"]').press('End');await page.keyboard.press('Escape');await page.waitForTimeout(300);
 await page.evaluate(()=>document.documentElement.classList.remove('dark'));const table=page.locator('.vp-doc table').nth(1);await table.evaluate(e=>{e.scrollLeft=0;window.scrollTo({top:e.getBoundingClientRect().top+scrollY-120,behavior:'instant'})});await page.waitForTimeout(350);
 const file='output/playwright/cola-formal-v1/model-score-table-320-left.png';await page.screenshot({path:file,animations:'disabled'});
 const section=page.locator('.vp-doc h2').filter({hasText:'成绩表里的分母'});await section.evaluate(e=>window.scrollTo({top:e.getBoundingClientRect().top+scrollY-110,behavior:'instant'}));await page.waitForTimeout(350);
 const heading='output/playwright/cola-formal-v1/model-evidence-heading-320.png';await page.screenshot({path:heading,animations:'disabled'});
 const metrics=await section.evaluate(e=>({top:e.getBoundingClientRect().top,root:document.documentElement.scrollWidth}));if(Math.abs(metrics.top-110)>5||metrics.root>321)throw Error(JSON.stringify(metrics));
 await page.getByRole('button',{name:'阅读设置',exact:true}).click();await page.getByRole('button',{name:'恢复默认',exact:true}).click();await page.keyboard.press('Escape');
 return {passed:true,screenshots:[file,heading],metrics};
}
