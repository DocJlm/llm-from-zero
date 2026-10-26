async page => {
 const assert=(ok,m)=>{if(!ok)throw Error(m)},base='http://127.0.0.1:4224/llm-from-zero/zh-cn/';
 await page.goto(base+'papers/seed-prover');const lab=page.locator('[data-proof-budget]');await lab.waitFor();const rows=[];
 const labels={pending:'尚未核完',proof:'已核证明',countermodel:'已核反模型',unknown:'unknown：预算耗尽'};
 const keys=__KEYS__;
 for(const c of __CASES__){
  await lab.getByRole('button',{name:'重置为引理分解',exact:true}).click();
  await lab.getByRole('combobox',{name:'当前目标',exact:true}).selectOption(c.target);
  await lab.getByRole('combobox',{name:'提案策略',exact:true}).selectOption(c.strategy);
  await lab.getByRole('combobox',{name:'根预算设置',exact:true}).selectOption(c.preset);
  assert(Number(await lab.getByLabel(/^已查看事件/).inputValue())===0,'configuration resets');
  for(let cursor=0;cursor<c.prefixes.length;cursor++){
   const actual=await lab.evaluate((e,keys)=>({status:e.querySelector('[data-proof-budget-status]').textContent,
    spent:keys.map(k=>Number(e.querySelector(`[data-proof-root-count="${k}"]`).textContent)),
    phase:keys.map(k=>Number(e.querySelector(`[data-proof-phase-count="${k}"]`).textContent))}),keys);
   const expected=c.prefixes[cursor];assert(JSON.stringify(actual.spent)===JSON.stringify(expected.spent),JSON.stringify({id:c.id,cursor,actual,expected}));
   assert(JSON.stringify(actual.phase)===JSON.stringify(expected.phase),'phase '+c.id+'/'+cursor);
   assert(actual.status===labels[expected.status],'status '+c.id+'/'+cursor);rows.push({id:c.id,cursor,...actual});
   if(cursor<c.prefixes.length-1)await lab.getByRole('button',{name:'下一步',exact:true}).click();
  }
  assert(await lab.getByRole('button',{name:'下一步',exact:true}).isDisabled(),'last disabled');
  await lab.getByRole('button',{name:'上一步',exact:true}).click();assert(await lab.locator('[data-proof-budget-status]').innerText()==='尚未核完','back pending');
  await lab.getByRole('button',{name:'查看最终记录',exact:true}).click();
 }
 return {passed:true,cases:__CASES__.length,prefix_states:rows.length,rows};
}
