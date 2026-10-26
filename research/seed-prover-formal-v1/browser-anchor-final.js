async page => {
 const base='http://127.0.0.1:4224/llm-from-zero/zh-cn/',rows=[];
 const cases=[['models/seed-formal-math','证明依赖检查','proof-dependencies'],
  ['models/seed-formal-math','跨子目标的预算账本','proof-budget'],
  ['course/11-reinforcement/answer-verifiers','证明依赖与缓存检查','proof-dependencies'],
  ['course/11-reinforcement/test-time-compute','跨子目标的根预算账本','proof-budget']];
 for(const [from,name,id] of cases){
  await page.goto(base+from);await page.locator('.reading-toolbar').waitFor();await page.waitForTimeout(900);
  await page.getByRole('link',{name,exact:true}).click();await page.waitForURL(new RegExp('#'+id+'$'));await page.waitForTimeout(1100);
  const state=await page.evaluate(id=>{const el=document.getElementById(id);return {hash:location.hash,y:scrollY,tag:el?.tagName,top:el?.getBoundingClientRect().top,childLoaded:!!el?.querySelector('.proof-lab')}},id);
  if(state.tag!=='DIV'||!state.childLoaded||state.top< -10||state.top>=200)throw Error(JSON.stringify({from,id,state}));
  rows.push({from,id,...state});
 }
 return {passed:true,actual_anchor_navigations:rows.length,rows};
}
