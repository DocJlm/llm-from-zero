async page => {
 const base='http://127.0.0.1:4217/llm-from-zero/zh-cn/',assert=(ok,m)=>{if(!ok)throw Error(m)},screenshots=[],formulas=[];
 await page.goto(base+'labs/warehouse-route');await page.locator('[data-seed-advantage]').waitFor();await page.setViewportSize({width:320,height:900});await page.evaluate(()=>document.documentElement.classList.add('dark'));
 await page.getByRole('button',{name:'阅读设置',exact:true}).click();const font=page.locator('#reading-preferences input[min="16"]');await font.focus();await font.press('End');await page.keyboard.press('Escape');
 const route=page.locator('[data-warehouse-route]');await route.locator('[data-preset="goal"]').click();await route.scrollIntoViewIfNeeded();
 const first='output/playwright/seed-formal/route-false-positive-320-dark.png';await route.screenshot({path:first,animations:'disabled'});screenshots.push(first);
 const gae=page.locator('[data-seed-advantage]'),length=gae.locator('[data-control="gae-length"]');await length.focus();await length.press('Home');for(let i=0;i<9;i++)await length.press('ArrowRight');await gae.locator('[data-control="gae-alpha"]').selectOption('0.05');
 const second='output/playwright/seed-formal/gae-invalid-domain-320-dark.png';await gae.screenshot({path:second,animations:'disabled'});screenshots.push(second);
 assert((await gae.locator('[data-value="gae-domain"]').innerText()).includes('越出允许范围'),'domain remains visible');
 assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'no horizontal page overflow');
 await page.goto(base+'papers/seed-thinking');await page.locator('.katex-display').first().waitFor();
 for(const [i,f] of (await page.locator('.katex-display').all()).entries()){
  const metrics=await f.evaluate(el=>{const before={width:el.clientWidth,scroll:el.scrollWidth};el.scrollLeft=el.scrollWidth;return {...before,scrollLeft:el.scrollLeft,height:el.getBoundingClientRect().height}});
  assert(metrics.height>0&&(metrics.scroll<=metrics.width+1||metrics.scrollLeft>0),'formula can be read by horizontal scrolling');formulas.push(metrics);
  if(i===0||i===2){const file=`output/playwright/seed-formal/formula-${i}-320-dark.png`;await f.screenshot({path:file,animations:'disabled'});screenshots.push(file)}
 }
 return {passed:true,viewport:320,font:22,formulas,screenshots};
}
