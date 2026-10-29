async page => {
 const assert=(v,m)=>{if(!v)throw Error(m)};
 const port=page.url().includes(':4235')?'4235':'4234';
 await page.goto('http://127.0.0.1:'+port+'/llm-from-zero/zh-cn/labs/revision-ledger');await page.locator('[data-revision-ledger]').waitFor();
 const rows=[];
 const check=async(value,max)=>{
  const s=await page.locator('[data-ledger-step]').evaluate(e=>({value:e.value,max:e.max,label:e.closest('label').textContent,answer:document.querySelector('[data-ledger-answer]').textContent}));
  assert(s.value===String(value)&&s.max===String(max),JSON.stringify(s));assert(s.label.includes(`${value} / ${max}`),'label');rows.push(s);
 };
 await check(4,4);await page.locator('[data-ledger-cancel="1"]').check();await check(5,5);await page.locator('[data-ledger-cancel="3"]').check();await check(6,6);
 await page.locator('[data-ledger-step]').focus();await page.keyboard.press('Home');await check(0,6);await page.keyboard.press('ArrowRight');await check(1,6);await page.keyboard.press('End');await check(6,6);
 await page.locator('[data-ledger-cancel="1"]').uncheck();await check(5,5);await page.locator('[data-ledger-cancel="3"]').uncheck();await check(4,4);await page.locator('[data-ledger-cancel="5"]').uncheck();await check(3,3);
 await page.locator('[data-ledger-reset]').click();await check(4,4);
 await page.locator('[data-ledger-cancel="1"]').check();await page.locator('[data-ledger-cancel="3"]').check();
 const table=[];
 for(const width of [320,390,768,1365]){
  await page.setViewportSize({width,height:900});await page.waitForTimeout(100);
  const s=await page.locator('[data-ledger-rule="reference"] .mg-answer-tokens').evaluate(e=>({text:e.textContent,whiteSpace:getComputedStyle(e).whiteSpace,wordBreak:getComputedStyle(e).wordBreak,document:document.documentElement.scrollWidth,viewport:innerWidth}));
  assert(s.text==='UNKNOWN / R5'&&s.whiteSpace==='nowrap'&&s.wordBreak==='normal'&&s.document<=s.viewport+1,JSON.stringify(s));table.push(s);
 }
 await page.locator('[data-ledger-reset]').click();return {passed:true,range_states:rows,atomic_output_cells:table,port,audit:page.__mistralGeneralAudit};
}
