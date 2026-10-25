async page => {
 const assert=(v,m)=>{if(!v)throw Error(m)};
 await page.goto('http://127.0.0.1:4217/llm-from-zero/zh-cn/labs/warehouse-route');await page.locator('[data-seed-advantage]').waitFor();await page.setViewportSize({width:320,height:900});
 const gae=page.locator('[data-seed-advantage]'),slider=gae.locator('[data-control="gae-length"]');await slider.focus();await slider.press('Home');for(let i=0;i<9;i++)await slider.press('ArrowRight');await gae.locator('[data-control="gae-alpha"]').selectOption('0.05');
 const table=gae.locator('.seed-table');await table.focus();await table.press('End');for(let i=0;i<12;i++)await table.press('ArrowRight');await page.waitForTimeout(250);
 const result=await table.evaluate(e=>({width:e.clientWidth,scroll:e.scrollWidth,left:e.scrollLeft,focused:document.activeElement===e,
       lastText:e.querySelector('tbody tr td:last-child').textContent,lastRight:e.querySelector('tbody tr td:last-child').getBoundingClientRect().right,containerRight:e.getBoundingClientRect().right}));
 assert(result.focused&&result.left>0&&result.lastRight<=result.containerRight+1,'overflow table is keyboard-scrollable');assert(result.lastText==='不可采用','complete rejection text remains available');
 await table.screenshot({path:'output/playwright/seed-formal/table-scrolled-320-dark.png',animations:'disabled'});
 return {passed:true,...result};
}
