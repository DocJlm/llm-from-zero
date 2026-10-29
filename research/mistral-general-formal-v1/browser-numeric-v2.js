async page => {
 const assert=(v,m)=>{if(!v)throw Error(m)},rows=[],screenshots=[];
 for(const [slug,label] of [['models/mistral-general-models','draft-geometry'],['papers/mistral-general','scaling'],['labs/revision-ledger','rules']]){
  await page.goto('http://127.0.0.1:4234/llm-from-zero/zh-cn/'+slug);await page.locator('[data-numeric-scroll] table').waitFor();await page.locator('.reading-toolbar').waitFor();await page.waitForLoadState('networkidle');await page.waitForTimeout(1100);
  const scroll=page.locator('[data-numeric-scroll]');
  for(const width of [320,390,768,1365])for(const dark of [false,true]){
   await page.setViewportSize({width,height:900});await page.evaluate(v=>document.documentElement.classList.toggle('dark',v),dark);
   await scroll.evaluate(e=>{e.scrollLeft=0;window.scrollTo({top:e.getBoundingClientRect().top+scrollY-130,behavior:'instant'})});await page.waitForTimeout(250);
   const metrics=await scroll.evaluate(e=>({viewport:innerWidth,document:document.documentElement.scrollWidth,observedDark:document.documentElement.classList.contains('dark'),
    left:e.scrollLeft,max:e.scrollWidth-e.clientWidth,width:e.clientWidth,tableWidth:e.querySelector('table').getBoundingClientRect().width,
    cells:[...e.querySelectorAll('td')].map(x=>({text:x.textContent,nowrap:getComputedStyle(x).whiteSpace,font:getComputedStyle(x).fontSize,height:x.getBoundingClientRect().height}))}));
   assert(metrics.document<=width+1&&metrics.max>0&&metrics.observedDark===dark,'region containment/theme');assert(metrics.cells.every(x=>x.nowrap==='nowrap'&&x.font==='19.8px'),'atomic numeric cells');
   await scroll.focus();for(let i=0;i<12;i++)await page.keyboard.press('ArrowRight');await page.waitForTimeout(180);const keyboard=await scroll.evaluate(e=>e.scrollLeft);assert(keyboard>0,'keyboard');
   await scroll.evaluate(e=>e.scrollLeft=0);await scroll.hover();await page.mouse.wheel(300,0);await page.waitForTimeout(180);const mouse=await scroll.evaluate(e=>e.scrollLeft);assert(mouse>0,'wheel');
   await scroll.evaluate(e=>e.scrollLeft=0);const file=`output/playwright/mistral-general-formal-v1/production-v2/numeric/${label}-${width}-${dark?'dark':'light'}.png`;
   await page.screenshot({path:file,animations:'disabled'});screenshots.push(file);rows.push({slug,width,dark,metrics,keyboard,mouse});
  }
  await page.setViewportSize({width:390,height:900});await page.evaluate(()=>document.documentElement.classList.add('dark'));await scroll.evaluate(e=>{e.scrollLeft=e.scrollWidth;window.scrollTo({top:e.getBoundingClientRect().top+scrollY-130,behavior:'instant'})});await page.waitForTimeout(250);
  const file=`output/playwright/mistral-general-formal-v1/production-v2/numeric/${label}-right-390-dark.png`;await page.screenshot({path:file,animations:'disabled'});screenshots.push(file);
 }
 return {passed:true,numeric_table_layout_combinations:24,rows,screenshots,audit:page.__mistralGeneralAudit};
}
