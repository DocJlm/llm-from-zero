async page => {
 const assert=(v,m)=>{if(!v)throw Error(m)},base='http://127.0.0.1:4221/llm-from-zero/zh-cn/',rows=[],screenshots=[];
 for(const slug of ['models/seed-code','papers/seed-coder','papers/seed-diffusion']){
  await page.goto(base+slug);await page.locator('.reading-toolbar').waitFor();await page.getByRole('button',{name:'阅读设置',exact:true}).click();const size=page.locator('#reading-preferences input[min="16"]');await size.focus();await size.press('End');await page.keyboard.press('Escape');
  await page.setViewportSize({width:320,height:900});await page.evaluate(()=>document.documentElement.classList.add('dark'));
  const formulas=page.locator('.vp-doc .katex-display');
  for(let i=0;i<await formulas.count();i++){
   const formula=formulas.nth(i);await formula.scrollIntoViewIfNeeded();
   const before=await formula.evaluate(e=>{const s=[e,...e.querySelectorAll('*')].find(x=>x.scrollWidth>x.clientWidth+1&&['auto','scroll'].includes(getComputedStyle(x).overflowX));return {height:e.getBoundingClientRect().height,width:e.getBoundingClientRect().width,scrollable:!!s,scrollMax:s?s.scrollWidth-s.clientWidth:0,mathError:!!e.querySelector('.katex-error'),document:document.documentElement.scrollWidth}});
   assert(before.height>0&&!before.mathError&&before.document<=321,'formula layout');
   const file=`output/playwright/seed-code-formal-v1/formula-${slug.replace('/','-')}-${i}-320-dark.png`;await formula.screenshot({path:file,animations:'disabled'});screenshots.push(file);
   if(before.scrollable){await formula.evaluate(e=>{const s=[e,...e.querySelectorAll('*')].find(x=>x.scrollWidth>x.clientWidth+1&&['auto','scroll'].includes(getComputedStyle(x).overflowX));s.scrollLeft=s.scrollWidth});const right=`output/playwright/seed-code-formal-v1/formula-${slug.replace('/','-')}-${i}-right.png`;await formula.screenshot({path:right,animations:'disabled'});screenshots.push(right)}
   rows.push({slug,index:i,before});
  }
 }
 await page.getByRole('button',{name:'阅读设置',exact:true}).click();await page.getByRole('button',{name:'恢复默认',exact:true}).click();await page.keyboard.press('Escape');
 return {passed:true,display_formulas:rows.length,rows,screenshots};
}
