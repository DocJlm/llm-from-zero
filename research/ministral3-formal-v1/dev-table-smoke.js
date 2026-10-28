async page => {
 const assert=(v,m)=>{if(!v)throw Error(m)},rows=[];
 for(const slug of ['models/mistral-small-models','labs/shop-count']){
  await page.goto('http://127.0.0.1:4233/llm-from-zero/zh-cn/'+slug);await page.locator('[data-numeric-scroll] table').waitFor();await page.waitForTimeout(1000);await page.setViewportSize({width:390,height:900});
  await page.getByRole('button',{name:'阅读设置',exact:true}).click();const size=page.locator('#reading-preferences input[min="16"]');await size.focus();await size.press('End');await page.keyboard.press('Escape');
  const scroll=page.locator('[data-numeric-scroll]');await scroll.scrollIntoViewIfNeeded();await scroll.focus();for(let i=0;i<12;i++)await page.keyboard.press('ArrowRight');await page.waitForTimeout(200);
  const metrics=await scroll.evaluate(e=>({viewport:innerWidth,document:document.documentElement.scrollWidth,left:e.scrollLeft,max:e.scrollWidth-e.clientWidth,
   table:!!e.querySelector('table'),cells:[...e.querySelectorAll('td')].map(x=>({text:x.textContent,nowrap:getComputedStyle(x).whiteSpace,font:getComputedStyle(x).fontSize}))}));
  assert(metrics.document<=391&&metrics.max>0&&metrics.left>0,'scroll region');assert(metrics.cells.length>0&&metrics.cells.every(x=>x.nowrap==='nowrap'&&x.font==='19.8px'),'atomic numeric cells');rows.push({slug,metrics});
 }
 return {passed:true,development_only:true,production_acceptance:false,rows};
}
