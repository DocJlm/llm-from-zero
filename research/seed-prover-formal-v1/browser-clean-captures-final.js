async page => {
 const assert=(v,m)=>{if(!v)throw Error(m)},base='http://127.0.0.1:4224/llm-from-zero/zh-cn/',shots=[],formulas=[],anchors=[];
 const settle=async()=>{await page.locator('.reading-toolbar').waitFor();await page.waitForTimeout(1000);await page.evaluate(()=>document.fonts.ready)};
 const position=async(locator)=>{await locator.evaluate(e=>window.scrollTo({top:e.getBoundingClientRect().top+scrollY-140,behavior:'instant'}));await page.waitForTimeout(250)};
 for(const dark of [false,true]){
  await page.setViewportSize({width:320,height:900});await page.goto(base+'papers/seed-prover');await page.locator('[data-proof-budget]').waitFor();await settle();await page.evaluate(v=>document.documentElement.classList.toggle('dark',v),dark);
  const lab=page.locator('[data-proof-budget]');await lab.getByRole('button',{name:'查看最终记录',exact:true}).click();const table=lab.locator('.proof-phase-table');await position(table);
  const filename=`output/playwright/seed-prover-formal-v1/final-clean-budget-table-320-${dark?'dark':'light'}.png`;await table.screenshot({path:filename,animations:'disabled'});shots.push(filename);
 }
 await page.evaluate(()=>document.documentElement.classList.remove('dark'));
 for(const slug of ['models/seed-formal-math','papers/seed-prover','papers/seed-prover-15']){
  await page.goto(base+slug);await settle();const nodes=page.locator('.katex-display');
  for(let i=0;i<await nodes.count();i++){
   const node=nodes.nth(i);await position(node);
   const metrics=await node.evaluate(e=>{const s=[e,...e.querySelectorAll('*')].find(x=>x.scrollWidth>x.clientWidth+1&&['auto','scroll'].includes(getComputedStyle(x).overflowX));if(s)s.scrollLeft=0;return {height:e.getBoundingClientRect().height,width:e.getBoundingClientRect().width,scrollable:!!s,max:s?s.scrollWidth-s.clientWidth:0,error:!!e.querySelector('.katex-error'),document:document.documentElement.scrollWidth}});
   assert(metrics.height>0&&!metrics.error&&metrics.document<=321,'formula metrics');
   const file=`output/playwright/seed-prover-formal-v1/final-clean-formula-${slug.replace('/','-')}-${i}-left.png`;await node.screenshot({path:file,animations:'disabled'});shots.push(file);
   if(metrics.scrollable){
    const moved=await node.evaluate(e=>{const s=[e,...e.querySelectorAll('*')].find(x=>x.scrollWidth>x.clientWidth+1&&['auto','scroll'].includes(getComputedStyle(x).overflowX));s.scrollLeft=s.scrollWidth;return s.scrollLeft});assert(moved>0,'formula right scroll');
    const right=file.replace('-left.png','-right.png');await node.screenshot({path:right,animations:'disabled'});shots.push(right);
   }
   formulas.push({slug,index:i,...metrics});
  }
 }
 await page.setViewportSize({width:1365,height:900});
 for(const [slug,selector,name] of [['papers/seed-prover','[data-proof-budget]','budget'],['papers/seed-prover-15','[data-proof-dependency]','proof']]){
  await page.goto(base+slug);await page.locator(selector).waitFor();await settle();await position(page.locator(selector));
  const file=`output/playwright/seed-prover-formal-v1/final-clean-${name}-desktop-header.png`;await page.screenshot({path:file,animations:'disabled'});shots.push(file);
 }
 for(const [name,id] of [['证明依赖检查','proof-dependencies'],['跨子目标的预算账本','proof-budget']]){
  await page.goto(base+'models/seed-formal-math');await settle();await page.getByRole('link',{name,exact:true}).click();await page.waitForURL(new RegExp('#'+id+'$'));await page.waitForTimeout(1100);
  const rect=await page.locator('#'+id).boundingBox();assert(rect.y>=-10&&rect.y<200,JSON.stringify({id,rect}));anchors.push({id,top:rect.y});
 }
 return {passed:true,display_formulas:formulas.length,formulas,anchors,screenshots:shots,scroll_capture_only_no_UI_hidden:true};
}
