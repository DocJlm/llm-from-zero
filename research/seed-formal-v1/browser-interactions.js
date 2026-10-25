async page => {
 const assert=(ok,m)=>{if(!ok)throw Error(m)},rows=[];
 page.__seedAudit={errors:[],console:[],badResponses:[],failed:[]};
 page.on('pageerror',e=>page.__seedAudit.errors.push(String(e)));
 page.on('console',m=>{if(m.type()==='error'||m.type()==='warning')page.__seedAudit.console.push(m.text())});
 page.on('response',r=>{if(r.status()>=400)page.__seedAudit.badResponses.push({url:r.url(),status:r.status()})});
 page.on('requestfailed',r=>page.__seedAudit.failed.push({url:r.url(),failure:r.failure()}));
 await page.reload();for(const selector of ['[data-warehouse-route]','[data-seed-advantage]','[data-seed-queue]'])await page.locator(selector).waitFor();
 const route=page.locator('[data-warehouse-route]');
 for(const [preset,strict] of [['valid',1],['goal',0],['order',0],['edge',0],['detour',1]]){
  await route.locator('[data-preset="'+preset+'"]').click();assert(await route.locator('[data-value="route-flawed"]').innerText()==='1 / 1','flawed '+preset);
  assert(await route.locator('[data-value="route-strict"]').innerText()===strict+' / 1','strict '+preset);rows.push({preset,strict,reason:await route.locator('[data-value="route-reason"]').innerText()});
 }
 await route.locator('[data-preset="valid"]').click();const budget=route.locator('[data-control="route-budget"]');await budget.focus();await budget.press('Home');
 assert(await budget.inputValue()==='3','budget keyboard');assert(await route.locator('[data-value="route-strict"]').innerText()==='0 / 1','STOP counts');
 await budget.press('ArrowRight');assert(await route.locator('[data-value="route-strict"]').innerText()==='1 / 1','exact budget');
 await route.locator('[data-control="route-answer"]').fill('C D B STOP B');assert((await route.locator('[data-value="route-reason"]').innerText()).includes('放在最后'),'suffix rejection');
 await route.getByRole('button',{name:'清空',exact:true}).click();assert(await route.locator('[data-value="route-strict"]').innerText()==='0 / 1','missing denominator');
 await route.locator('[data-preset="valid"]').click();for(let i=0;i<4;i++)await budget.press('ArrowRight');
 const gae=page.locator('[data-seed-advantage]');assert(await gae.locator('[data-value="mean-token"]').innerText()==='2.600','token mean');
 const length=gae.locator('[data-control="gae-length"]');await length.focus();await length.press('Home');for(let i=0;i<9;i++)await length.press('ArrowRight');
 await gae.locator('[data-control="gae-alpha"]').selectOption('0.05');assert((await gae.locator('[data-value="gae-domain"]').innerText()).includes('越出允许范围'),'lambda rejection');
 assert(await gae.locator('[data-value="gae-adaptive-0"]').innerText()==='不可采用','no hidden clamp');
 await gae.locator('[data-control="gae-alpha"]').selectOption('1');assert(await gae.locator('[data-value="gae-adaptive-2"]').innerText()==='1.000000','terminal coefficient');
 await length.focus();await length.press('Home');for(let i=0;i<63;i++)await length.press('ArrowRight');
 const mean=gae.locator('[data-control="mean-length"]');await mean.focus();await mean.press('Home');await mean.press('ArrowRight');
 assert(await gae.locator('[data-value="mean-token"]').innerText()==='2.000','equal lengths');for(let i=0;i<6;i++)await mean.press('ArrowRight');
 const queue=page.locator('[data-seed-queue]');
 for(const [q,time,pending] of [['0.5','8','4 / 4'],['0.75','24','6 / 2'],['1','63','8 / 0']]){
  await queue.locator('[data-control="queue-fraction"]').selectOption(q);assert(await queue.locator('[data-value="queue-boundary"]').innerText()===time,'release time');assert(await queue.locator('[data-value="queue-pending"]').innerText()===pending,'pending denominator');rows.push({q,time,pending});
 }
 await queue.locator('[data-control="queue-fraction"]').selectOption('0.5');await queue.locator('[data-control="queue-row"]').selectOption('4');
 const real=await queue.locator('.real-tokens').innerText();assert(real.includes('版本2')&&real.includes('版本4'),'actual mixed policy versions');
 const ids=await page.locator('[id]').evaluateAll(xs=>xs.map(x=>x.id));assert(ids.length===new Set(ids).size,'unique stable IDs');
 return {passed:true,route_cases:5,keyboard_budget_and_GAE:true,domain_rejection:true,token_mean:true,virtual_cases:3,actual_mixed_versions:true,rows,audit:page.__seedAudit};
}
