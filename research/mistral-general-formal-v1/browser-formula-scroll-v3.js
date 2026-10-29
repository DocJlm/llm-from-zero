async page => {
 const assert=(v,m)=>{if(!v)throw Error(m)},rows=[];
 await page.goto('http://127.0.0.1:4234/llm-from-zero/zh-cn/labs/revision-ledger');await page.locator('.reading-toolbar').waitFor();await page.waitForLoadState('networkidle');await page.waitForTimeout(1100);
 const formula=page.locator('.katex-display').first();
 for(const width of [390,1365]){
  await page.setViewportSize({width,height:900});await formula.evaluate(e=>{e.scrollLeft=0;window.scrollTo({top:e.getBoundingClientRect().top+scrollY-130,behavior:'instant'})});
  await formula.focus();const focused=await formula.evaluate(e=>e===document.activeElement);
  for(let i=0;i<12;i++)await page.keyboard.press('ArrowRight');await page.waitForTimeout(200);
  const state=await formula.evaluate(e=>({tag:e.tagName,tabindex:e.getAttribute('tabindex'),max:e.scrollWidth-e.clientWidth,left:e.scrollLeft,document:document.documentElement.scrollWidth,viewport:innerWidth,text:e.textContent}));
  assert(state.max>0&&focused&&state.left>0&&state.document<=width+1,JSON.stringify({focused,state}));rows.push({width,focused,...state});
 }
 await formula.evaluate(e=>e.scrollLeft=e.scrollWidth);const path='output/playwright/mistral-general-formal-v1/production-v3/details/cache-formula-right-1365.png';await page.screenshot({path,animations:'disabled'});
 return {passed:true,keyboard_scrollable_formulas:rows,path,audit:page.__mistralGeneralAudit};
}
