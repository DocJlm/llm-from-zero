async page => {
 const rows=[],base='http://127.0.0.1:4223/llm-from-zero/zh-cn/';await page.setViewportSize({width:320,height:900});
 for(const slug of ['papers/cola','models/seed-continuous']){
  await page.goto(base+slug);await page.locator('.reading-toolbar').waitFor();await page.waitForTimeout(350);
  await page.getByRole('button',{name:'阅读设置',exact:true}).click();const size=page.locator('#reading-preferences input[min="16"]');await size.focus();await size.press('End');await page.keyboard.press('Escape');await page.waitForTimeout(350);
  for(let i=0;i<await page.locator('.vp-doc table').count();i++){
   const table=page.locator('.vp-doc table').nth(i);await table.scrollIntoViewIfNeeded();
   const before=await table.evaluate(e=>{let s=e;while(s&&!(s.scrollWidth>s.clientWidth+1&&['auto','scroll'].includes(getComputedStyle(s).overflowX)))s=s.parentElement;const info=x=>x?{tag:x.tagName,class:x.className,width:x.getBoundingClientRect().width,scroll:x.scrollWidth,client:x.clientWidth,left:x.scrollLeft,overflow:getComputedStyle(x).overflowX,behavior:getComputedStyle(x).scrollBehavior}:null;return {root:document.documentElement.scrollWidth,viewport:innerWidth,table:info(e),scroller:info(s)}});
   await table.evaluate(e=>{let s=e;while(s&&!(s.scrollWidth>s.clientWidth+1&&['auto','scroll'].includes(getComputedStyle(s).overflowX)))s=s.parentElement;if(s)s.scrollTo({left:s.scrollWidth,behavior:'instant'})});await page.waitForTimeout(100);
   const after=await table.evaluate(e=>{let s=e;while(s&&!(s.scrollWidth>s.clientWidth+1&&['auto','scroll'].includes(getComputedStyle(s).overflowX)))s=s.parentElement;return {root:document.documentElement.scrollWidth,left:s?.scrollLeft??0,max:s?s.scrollWidth-s.clientWidth:0}});
   const file=`output/playwright/cola-formal-v1/table-${slug.replace('/','-')}-${i}-right.png`;await page.screenshot({path:file,animations:'disabled'});rows.push({slug,index:i,before,after,screenshot:file})
  }
 }
 return {rows};
}
