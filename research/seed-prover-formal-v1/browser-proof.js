async page => {
 const assert=(ok,m)=>{if(!ok)throw Error(m)},base='http://127.0.0.1:4224/llm-from-zero/zh-cn/';
 await page.goto(base+'papers/seed-prover-15');const lab=page.locator('[data-proof-dependency]');await lab.waitFor();const rows=[];
 const labels={pending:'尚未核完',proof:'已核证明',countermodel:'已核反模型',invalid:'证据被拒绝'};
 for(const c of [{"id":"direct","trace":[{"code":"ok","known":["A","B"],"stage":"step-0","status":"passed"},{"code":"ok","known":["A","B","C"],"stage":"step-1","status":"passed"},{"code":"ok","known":["A","B","C","D"],"stage":"step-2","status":"passed"},{"code":"full_replay_passed","known":["A","B","C","D"],"stage":"final","status":"passed"}],"verdict":{"accepted":true,"code":"full_replay_passed","status":"proof"}},{"id":"wrong-target","trace":[{"code":"ok","known":["A","B"],"stage":"step-0","status":"passed"},{"code":"ok","known":["A","B","C"],"stage":"step-1","status":"passed"},{"code":"ok","known":["A","B","C","D"],"stage":"step-2","status":"passed"},{"code":"wrong_target","known":["A","B","C","D"],"stage":"final","status":"rejected"}],"verdict":{"accepted":false,"code":"wrong_target","status":"invalid"}},{"id":"missing-premise","trace":[{"code":"ok","known":["A","B"],"stage":"step-0","status":"passed"},{"code":"missing_fact","known":["A","B"],"stage":"step-1","status":"rejected"}],"verdict":{"accepted":false,"code":"missing_fact","status":"invalid"}},{"id":"cache","trace":[{"code":"ok","known":["A","B"],"stage":"cache-0","status":"passed"},{"code":"ok","known":["A","B","C"],"stage":"cache-1","status":"passed"},{"code":"ok","known":["A","B","C","D"],"stage":"step-0","status":"passed"},{"code":"full_replay_passed","known":["A","B","C","D"],"stage":"final","status":"passed"}],"verdict":{"accepted":true,"code":"full_replay_passed","status":"proof"}},{"id":"cycle","trace":[{"code":"unproved_or_cyclic_lemma","known":["A"],"stage":"cache-0","status":"rejected"}],"verdict":{"accepted":false,"code":"unproved_or_cyclic_lemma","status":"invalid"}},{"id":"changed-prefix","trace":[{"code":"ok","known":["A","B"],"stage":"cache-0","status":"passed"},{"code":"changed_proven_prefix","known":["A","B"],"stage":"replan","status":"rejected"}],"verdict":{"accepted":false,"code":"changed_proven_prefix","status":"invalid"}},{"id":"countermodel","trace":[{"code":"ok","known":["A","B","C","D"],"stage":"assignment","status":"passed"},{"code":"countermodel_checked","known":["A","B","C","D"],"stage":"final","status":"passed"}],"verdict":{"accepted":true,"code":"countermodel_checked","status":"countermodel"}}]){
  await lab.getByRole('combobox',{name:'选择一份待检查的证据',exact:true}).selectOption(c.id);
  assert(Number(await lab.getByLabel(/^已检查/).inputValue())===0,'selection resets cursor');
  for(let cursor=0;cursor<=c.trace.length;cursor++){
   const actual=await lab.evaluate(e=>({status:e.querySelector('[data-proof-status]').textContent,
    known:[...e.querySelectorAll('[data-proof-atom][data-established="true"]')].map(x=>x.getAttribute('data-proof-atom')),
    atomStates:[...e.querySelectorAll('[data-proof-atom]')].map(x=>x.getAttribute('data-proof-atom-state')),
    stages:[...e.querySelectorAll('[data-proof-stage]')].map(x=>x.getAttribute('data-stage-status'))}));
   assert(actual.status===labels[cursor===c.trace.length?c.verdict.status:'pending'],JSON.stringify({id:c.id,cursor,actual}));
   assert(JSON.stringify(actual.known)===JSON.stringify(cursor?c.trace[cursor-1].known:['A']),'known atoms '+c.id);
   assert(actual.stages.every((s,i)=>s===(i<cursor?c.trace[i].status:'pending')),'step status '+c.id);
   if(c.id==='countermodel'&&cursor>0)assert(JSON.stringify(actual.atomStates)===JSON.stringify(['真','真','真','真','假','假','假','假']),'checked false values are false, not pending');
   rows.push({id:c.id,cursor,...actual});
   if(cursor<c.trace.length)await lab.getByRole('button',{name:'下一步',exact:true}).click();
  }
  assert(await lab.getByRole('button',{name:'下一步',exact:true}).isDisabled(),'last disabled');
  await lab.getByRole('button',{name:'上一步',exact:true}).click();assert(await lab.locator('[data-proof-status]').innerText()==='尚未核完','back pending');
  await lab.getByRole('button',{name:'完成这份检查',exact:true}).click();assert(await lab.locator('[data-proof-status]').innerText()===labels[c.verdict.status],'finish verdict');
 }
 await lab.getByRole('button',{name:'重置为完整三步链',exact:true}).click();const slider=lab.getByLabel(/^已检查/);await slider.focus();await slider.press('End');
 const focus=await slider.evaluate(e=>({active:document.activeElement===e,outline:getComputedStyle(e).outlineWidth}));assert(focus.active&&parseFloat(focus.outline)>=3,'visible keyboard focus');
 assert(await lab.locator('[data-proof-status]').innerText()==='已核证明','keyboard end');
 await page.reload();await page.locator('[data-proof-dependency]').waitFor();assert(await page.locator('[data-proof-dependency] [data-proof-status]').innerText()==='尚未核完','reload default');
 return {passed:true,cases:7,states:rows.length,keyboard_focus:focus,rows};
}
