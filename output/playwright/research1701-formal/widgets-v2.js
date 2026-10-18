async page => {
  const checks=[],shots=[],assert=(v,m)=>{if(!v)throw Error(m)},w=mode=>page.locator('.rq-lab[data-research-mode="'+mode+'"]')
  const capture=async(mode,name)=>{await w(mode).evaluate(e=>scrollTo({top:scrollY+e.getBoundingClientRect().top-100,behavior:'instant'}));const path='output/playwright/research1701-formal/'+name+'.png';await page.screenshot({path,animations:'disabled'});shots.push(path)}
  try{
    const weights=w('weights'),states=w('states');const before=await weights.locator('tbody tr').evaluateAll(es=>es.map(e=>Array.from(e.querySelectorAll('td')).slice(0,2).map(x=>x.textContent)))
    assert(await weights.locator('.rq-result strong').innerText()==='3/8','question average');await weights.getByRole('combobox',{name:'平均对象',exact:true}).selectOption('parent')
    assert(await weights.locator('.rq-result strong').innerText()==='1/3','parent average');const q5=weights.locator('tbody tr').filter({hasText:'Q5 / P3'});assert((await q5.innerText()).includes('1/12'),'P3 per-question weight')
    const after=await weights.locator('tbody tr').evaluateAll(es=>es.map(e=>Array.from(e.querySelectorAll('td')).slice(0,2).map(x=>x.textContent)));assert(JSON.stringify(before)===JSON.stringify(after),'outcomes unchanged');checks.push({weighting:'parent',result:'1/3',outcomesUnchanged:true});await capture('weights','weights-desktop-parent')
    await weights.getByText('查看算例输入、结果与来源身份',{exact:true}).click();const wr=JSON.parse(await weights.locator('.rq-record pre').innerText());assert(wr.result.rows[4].weight==='1/12'&&wr.result.model_execution===false,'visible raw result');await weights.getByText('查看算例输入、结果与来源身份',{exact:true}).click();checks.push({rawSourceRecord:true})
    await states.getByText('查看算例输入、结果与来源身份',{exact:true}).click()
    for(const [value,diff,completion,conditional] of [['timeout','3/8','7/8','6/7'],['not_run',null,'7/8','6/7'],['success','1/2','1','7/8'],['failure','3/8','1','3/4']]){
      await states.getByRole('combobox',{name:'Q6的B处于什么状态',exact:true}).selectOption(value);const r=JSON.parse(await states.locator('.rq-record pre').innerText()).result
      assert(r.difference===diff&&r.conditions.B.completion_fraction===completion&&r.conditions.B.success_given_complete===conditional,'state '+value)
      if(value==='not_run'){assert(r.bounds.join(',')==='3/8,1/2'&&r.rows[5].B.success===null,'unresolved bounds');assert((await states.locator('.rq-result').innerText()).includes('最终点估计未定义'),'undefined point visible')}
      checks.push({state:value,difference:r.difference,bounds:r.bounds,completion,conditional})
    }
    await states.getByRole('combobox',{name:'Q6的B处于什么状态',exact:true}).selectOption('not_run');await states.getByText('查看算例输入、结果与来源身份',{exact:true}).click();await capture('states','states-desktop-unresolved')
    await weights.getByRole('button',{name:'复位本例',exact:true}).click();assert(await weights.getByRole('combobox',{name:'平均对象',exact:true}).inputValue()==='question','weight reset');assert(await states.getByRole('combobox',{name:'Q6的B处于什么状态',exact:true}).inputValue()==='not_run','separate instance state')
    await states.getByRole('button',{name:'复位本例',exact:true}).click();assert(await states.getByRole('combobox',{name:'Q6的B处于什么状态',exact:true}).inputValue()==='timeout','state reset');checks.push({independentReset:true})
    const select=weights.getByRole('combobox',{name:'平均对象',exact:true});await select.focus();await select.press('ArrowDown');await select.press('Enter');assert(await select.inputValue()==='parent','keyboard selection');const focus=await select.evaluate(e=>({visible:e.matches(':focus-visible'),style:getComputedStyle(e).outlineStyle,width:parseFloat(getComputedStyle(e).outlineWidth)}));assert(focus.visible&&focus.style!=='none'&&focus.width>=2,'keyboard focus');checks.push({keyboardSelect:true,focus});await weights.getByRole('button',{name:'复位本例',exact:true}).click()
    return {passed:Object.values(page.researchQA).every(a=>!a.length),checks,shots,diagnostics:page.researchQA}
  }catch(e){return {passed:false,error:String(e),checks,shots,diagnostics:page.researchQA}}
}
