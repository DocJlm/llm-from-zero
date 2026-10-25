async page => {
 const assert=(ok,m)=>{if(!ok)throw Error(m)},rows=[];
 page.__mtAudit={errors:[],console:[],badResponses:[],failed:[]};
 page.on('pageerror',e=>page.__mtAudit.errors.push(String(e)));
 page.on('console',m=>{if(m.type()==='error'||m.type()==='warning')page.__mtAudit.console.push(m.text())});
 page.on('response',r=>{if(r.status()>=400)page.__mtAudit.badResponses.push({url:r.url(),status:r.status()})});
 page.on('requestfailed',r=>page.__mtAudit.failed.push({url:r.url(),failure:r.failure()}));
 await page.reload();await page.locator('[data-translation-contract]').waitFor();await page.locator('[data-translation-kl]').waitFor();await page.locator('[data-translation-packed]').waitFor();
 const contract=page.locator('[data-translation-contract]');
 for(const [key,expected] of [['negation',[false,true,true]],['unit',[false,true,true]],['variable',[false,false,true]],['type',[true,true,false]],['missing',[false,false,false]]]){
  await contract.getByRole('button',{name:'恢复正确对照',exact:true}).click();await contract.locator('[data-control="notice-'+key+'"]').check();
  const gates=[];for(const name of ['semantic','placeholder','structure'])gates.push(await contract.locator('[data-value="notice-'+name+'"]').innerText()==='通过');
  assert(JSON.stringify(gates)===JSON.stringify(expected),'contract '+key);assert((await contract.locator('[data-value="notice-joint"]').innerText()).includes('0/1'),'denominator '+key);rows.push({contract:key,gates});
 }
 await contract.getByRole('button',{name:'恢复正确对照',exact:true}).click();assert((await contract.locator('[data-value="notice-joint"]').innerText()).includes('1/1'),'contract reset');
 const kl=page.locator('[data-translation-kl]'),slider=kl.locator('[data-control="kl-probability"]');
 assert(await kl.locator('[data-value="kl-reverse"]').innerText()==='0.6334','reverse start');assert(await kl.locator('[data-value="kl-forward"]').innerText()==='1.5812','forward start');
 await slider.focus();await slider.press('Home');assert(await slider.inputValue()==='1','keyboard lower limit');assert(await kl.locator('[data-value="kl-reverse"]').innerText()==='0.6334','symmetric reverse');
 await kl.locator('[data-control="kl-direction"]').selectOption('forward');assert((await kl.locator('[data-value="kl-explanation"]').innerText()).includes('教师概率作权重'),'forward explanation');
 await kl.getByRole('button',{name:'学生保留甲和乙',exact:true}).click();assert(await slider.inputValue()==='49','balanced preset');
 const balanced={reverse:Number(await kl.locator('[data-value="kl-reverse"]').innerText()),forward:Number(await kl.locator('[data-value="kl-forward"]').innerText())};assert(balanced.reverse<.01&&balanced.forward<.01,'balanced small KL');rows.push({kl:'balanced',...balanced});
 await kl.getByRole('button',{name:'学生几乎只选甲',exact:true}).click();
 const packed=page.locator('[data-translation-packed]');
 for(const [bits,group,columns,total,scales] of [[4,64,128,86016,8192],[8,64,128,151552,8192],[4,16,128,110592,32768],[4,64,130,122880,12288],[4,128,130,151552,8192]]){
  await packed.locator('[data-control="packed-bits"]').selectOption(String(bits));await packed.locator('[data-control="packed-group"]').selectOption(String(group));await packed.locator('[data-control="packed-columns"]').selectOption(String(columns));
  const number=async key=>Number((await packed.locator('[data-value="packed-'+key+'"]').innerText()).replace(/[^0-9]/g,''));
  assert(await number('total')===total,'packed total');assert(await number('scales')===scales,'packed scales');rows.push({packed:{bits,group,columns,total,scales}});
 }
 await packed.getByRole('button',{name:'恢复4位、每组64个',exact:true}).click();
 const ids=await page.locator('[id]').evaluateAll(xs=>xs.map(e=>e.id));assert(ids.length===new Set(ids).size,'unique SSR/client ids');
 return {passed:true,contract_cases:5,contract_reset:true,kl_keyboard_and_both_directions:true,packed_hand_cases:5,rows,audit:page.__mtAudit};
}
