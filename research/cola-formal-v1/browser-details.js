async page => {
 const base='http://127.0.0.1:4223/llm-from-zero/zh-cn/',shots=[];
 await page.goto(base+'papers/cola');await page.locator('[data-cola-probability]').waitFor();await page.setViewportSize({width:320,height:900});await page.evaluate(()=>document.documentElement.classList.add('dark'));
 await page.getByRole('button',{name:'阅读设置',exact:true}).click();await page.locator('#reading-preferences input[min="16"]').focus();await page.locator('#reading-preferences input[min="16"]').press('End');await page.keyboard.press('Escape');
 const formula=page.locator('.vp-doc .katex-display').nth(2);await formula.scrollIntoViewIfNeeded();
 const metrics=await formula.evaluate(e=>{const s=[e,...e.querySelectorAll('*')].find(x=>x.scrollWidth>x.clientWidth+1&&['auto','scroll'].includes(getComputedStyle(x).overflowX));if(s)s.scrollTo({left:(s.scrollWidth-s.clientWidth)/2,behavior:'instant'});return {height:e.getBoundingClientRect().height,scroller:!!s,max:s?s.scrollWidth-s.clientWidth:0}});
 const f='output/playwright/cola-formal-v1/formula-elbo-middle.png';await formula.screenshot({path:f,animations:'disabled'});shots.push(f);
 const p=page.locator('[data-cola-probability]');await p.getByRole('button',{name:'总写甲，但q选错路线',exact:true}).click();
 for(const mode of ['manual','posterior']){
  await p.getByRole('combobox',{name:'编码器q怎样选卡',exact:true}).selectOption(mode);
  await p.locator('.cola-stats').evaluate(e=>window.scrollTo({top:e.getBoundingClientRect().top+scrollY-110,behavior:'instant'}));await page.waitForTimeout(250);
  const name=`output/playwright/cola-formal-v1/probability-constant-${mode}-320.png`;await page.screenshot({path:name,animations:'disabled'});shots.push(name)
 }
 await p.getByRole('button',{name:'重置为红蓝各半',exact:true}).click();await page.getByRole('button',{name:'阅读设置',exact:true}).click();await page.getByRole('button',{name:'恢复默认',exact:true}).click();await page.keyboard.press('Escape');
 return {passed:true,formula_middle:metrics,screenshots:shots};
}
