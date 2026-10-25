async page => {
 const base='http://127.0.0.1:4218/llm-from-zero/zh-cn/',rows=[],screenshots=[];
 await page.setViewportSize({width:320,height:900});
 for(const slug of ['models/seed-oss','papers/seed-oss']){
  await page.goto(base+slug);await page.waitForFunction(()=>!!document.querySelector('#app')?.__vue_app__);await page.waitForTimeout(300);
  await page.getByRole('button',{name:'阅读设置',exact:true}).click();await page.locator('#reading-preferences input[min="16"]').focus();await page.locator('#reading-preferences input[min="16"]').press('End');await page.keyboard.press('Escape');
  await page.evaluate(()=>document.documentElement.classList.add('dark'));
  const formulas=page.locator('.katex-display');for(let i=0;i<await formulas.count();i++){
   const f=formulas.nth(i);await f.evaluate(e=>e.scrollLeft=e.scrollWidth);
   const m=await f.evaluate(e=>({width:e.clientWidth,scroll:e.scrollWidth,left:e.scrollLeft,height:e.clientHeight,error:!!e.querySelector('.katex-error'),dark:document.documentElement.classList.contains('dark')}));if(m.error||!m.height||!m.dark||m.left+m.width<m.scroll-1)throw Error('formula bounds');
   const file=`output/playwright/seed-oss-formal/formula-${slug.split('/')[0]}-${i}-320-dark.png`;await f.screenshot({path:file,animations:'disabled',style:'.VPNav {visibility:hidden!important}'});screenshots.push(file);rows.push({slug,i,...m});
  }
  await page.getByRole('button',{name:'阅读设置',exact:true}).click();await page.getByRole('button',{name:'恢复默认',exact:true}).click();await page.keyboard.press('Escape');
 }
 return {passed:true,rows,screenshots};
}
