async page => {
 const base='http://127.0.0.1:4221/llm-from-zero/zh-cn/',rows=[],screenshots=[];
 for(const slug of ['models/seed-code','papers/seed-diffusion']){
  await page.goto(base+slug);await page.locator('.reading-toolbar').waitFor();await page.setViewportSize({width:390,height:900});await page.getByRole('button',{name:'阅读设置',exact:true}).click();const size=page.locator('#reading-preferences input[min="16"]');await size.focus();await size.press('End');await page.keyboard.press('Escape');await page.evaluate(()=>document.documentElement.classList.add('dark'));
  const tables=page.locator('.vp-doc table');
  for(let i=0;i<await tables.count();i++){
   const table=tables.nth(i);await table.scrollIntoViewIfNeeded();
   const read=async()=>table.evaluate(t=>{let e=t;while(e&&e!==document.body){if(e.scrollWidth>e.clientWidth+1&&['auto','scroll'].includes(getComputedStyle(e).overflowX))break;e=e.parentElement}return {document:document.documentElement.scrollWidth,tableWidth:t.getBoundingClientRect().width,scrollable:!!e&&e!==document.body,scrollLeft:e?.scrollLeft||0,scrollMax:e?e.scrollWidth-e.clientWidth:0}});
   const before=await read();if(before.document>391)throw Error('Table document overflow');
   const left=`output/playwright/seed-code-formal-v1/table-${slug.replace('/','-')}-${i}-left.png`;await page.screenshot({path:left,animations:'disabled'});screenshots.push(left);
   if(before.scrollable){await table.evaluate(t=>{let e=t;while(e&&e!==document.body){if(e.scrollWidth>e.clientWidth+1&&['auto','scroll'].includes(getComputedStyle(e).overflowX)){e.scrollLeft=e.scrollWidth;return}e=e.parentElement}});const right=`output/playwright/seed-code-formal-v1/table-${slug.replace('/','-')}-${i}-right.png`;await page.screenshot({path:right,animations:'disabled'});screenshots.push(right)}
   const after=await read();if(before.scrollable&&after.scrollLeft<=0)throw Error('Table cannot scroll');rows.push({slug,index:i,before,after});
  }
 }
 await page.getByRole('button',{name:'阅读设置',exact:true}).click();await page.getByRole('button',{name:'恢复默认',exact:true}).click();await page.keyboard.press('Escape');
 return {passed:true,tables:rows.length,article_font_px:22,rows,screenshots};
}
