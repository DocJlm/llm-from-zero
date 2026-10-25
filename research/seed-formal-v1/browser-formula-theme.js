async page => {
 const base='http://127.0.0.1:4217/llm-from-zero/zh-cn/',assert=(v,m)=>{if(!v)throw Error(m)},rows=[],screenshots=[];
 await page.setViewportSize({width:320,height:900});await page.goto(base+'papers/seed-thinking');await page.locator('.katex-display').first().waitFor();
 await page.evaluate(()=>document.documentElement.classList.add('dark'));
 for(const i of [0,2]){const f=page.locator('.katex-display').nth(i);await f.evaluate(e=>e.scrollLeft=e.scrollWidth);const file=`output/playwright/seed-formal/formula-${i}-320-dark-verified.png`;await f.screenshot({path:file,animations:'disabled'});screenshots.push(file);rows.push({formula:i,dark:await page.evaluate(()=>document.documentElement.classList.contains('dark'))})}
 await page.goto(base+'labs/warehouse-route');await page.locator('[data-seed-advantage]').waitFor();await page.evaluate(()=>document.documentElement.classList.add('dark'));
 const gae=page.locator('[data-seed-advantage]'),slider=gae.locator('[data-control="gae-length"]');await slider.focus();await slider.press('Home');for(let i=0;i<9;i++)await slider.press('ArrowRight');await gae.locator('[data-control="gae-alpha"]').selectOption('0.05');
 const table=gae.locator('.seed-table');await table.focus();for(let i=0;i<12;i++)await table.press('ArrowRight');await page.waitForTimeout(250);
 const metrics=await table.evaluate(e=>({dark:document.documentElement.classList.contains('dark'),focused:document.activeElement===e,left:e.scrollLeft,scroll:e.scrollWidth,width:e.clientWidth}));assert(metrics.dark&&metrics.focused&&metrics.left>0,'dark keyboard table');rows.push(metrics);
 const file='output/playwright/seed-formal/table-scrolled-320-dark-verified.png';await table.screenshot({path:file,animations:'disabled'});screenshots.push(file);
 assert(rows.every(x=>x.dark),'actual dark theme recorded');return {passed:true,rows,screenshots};
}
