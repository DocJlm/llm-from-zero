async page => {
  const checks=[],shots=[],assert=(ok,m)=>{if(!ok)throw Error(m)},same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
  const w=m=>page.locator('[data-dit-mode="'+m+'"]'),read=async m=>JSON.parse(await w(m).locator('.raw-record pre').textContent());
  const reset=async m=>w(m).getByRole('button',{name:'复位本例',exact:true}).click();
  async function shot(locator,name){await locator.evaluate(e=>scrollTo(0,scrollY+e.getBoundingClientRect().top-90));await page.waitForTimeout(100);const path='output/playwright/dit1614-formal/'+name+'.png';await page.screenshot({path,fullPage:false});shots.push(path)}
  try {
    await page.setViewportSize({width:1440,height:1000});
    await w('patch').getByRole('checkbox').check();let r=(await read('patch')).result;
    assert(r.mismatches===24&&await w('patch').locator('.wrong').count()===12,'patch marks on integrated page');checks.push({mode:'patch',wrongCoordinates:24});await reset('patch');
    const before=(await read('attention')).result.outputs_by_original_id;
    await w('attention').getByRole('combobox',{name:'重排方式',exact:true}).selectOption('reassign');r=(await read('attention')).result;
    assert(r.outputs_by_original_id.flat().some((x,i)=>Math.abs(x-before.flat()[i])>.01),'position reassignment');checks.push({mode:'attention',reassignedPositionsChangeOutput:true});await reset('attention');
    await w('modulation').getByRole('button',{name:'两门归零',exact:true}).click();r=(await read('modulation')).result;
    assert(same(r.rows.map(x=>x.output),[[1,3],[2,6]])&&r.summed_output_gate_gradient.every(x=>x!==0),'zero gates retain derivative');checks.push({mode:'modulation',zeroGateAndDerivative:true});await reset('modulation');
    await w('gradient').getByRole('button',{name:'第3轮',exact:true}).click();r=await read('gradient');
    assert(r.input.displayed_step===3&&(await w('gradient').locator('table').textContent()).includes('-0.57055664'),'third step rendered');checks.push({mode:'gradient',thirdStepVisible:true});await reset('gradient');
    await w('budget').getByRole('combobox',{name:'选择骨干',exact:true}).selectOption('D64-L4-P1');r=(await read('budget')).result;
    assert(r.parameter_ratio<1&&r.MAC_ratio>4&&r.equal_principal_budget_updates===926,'fixed budget');checks.push({mode:'budget',parametersLessAndMatrixCostGreater:true,updates:926});await reset('budget');

    const cfg=w('guidance');assert((await cfg.ariaSnapshot()).includes('作者批量'),'current entry observed');
    await cfg.getByRole('button',{name:'观察s=0',exact:true}).click();r=await read('guidance');
    assert(r.input.scale===0&&r.result.valid_execution===false&&r.result.effective_noise===null,'author zero rejected');
    assert(['branches','rounds','actual_images','extra_images','network_calls','branch_sample_evaluations'].every(k=>r.result[k]===null),'rejected sampling fields null');
    assert(same(await cfg.locator('td.result').allTextContents(),['不执行','不执行','不执行','不执行']),'no invented effective vector');
    assert(await cfg.locator('.stats').count()===0&&(await cfg.locator('.formula').textContent()).includes('拒绝当前强度'),'no false zero-cost cards');
    await cfg.getByRole('button',{name:'复制当前记录',exact:true}).click();const rejectedCopy=JSON.parse(await page.evaluate(()=>navigator.clipboard.readText()));assert(same(rejectedCopy,r),'rejected JSON clipboard');
    assert(rejectedCopy.result.author_entry_contract.minimum_cfg_scale===1,'source constraint exported');
    await shot(cfg,'desktop-cfg-rejected');await page.setViewportSize({width:390,height:844});await shot(cfg.locator('.note'),'mobile-cfg-rejected');
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'rejected mobile layout');
    const slider=cfg.getByRole('slider',{name:/CFG强度/});await slider.press('ArrowRight');await slider.press('ArrowRight');r=await read('guidance');
    assert(r.input.scale===.5&&!r.result.valid_execution,'fractional author scale rejected');checks.push({mode:'guidance',authorScale0AndHalfRejected:true,rejectedFieldsNull:true,rejectedJSONCopied:true});

    await cfg.getByRole('button',{name:'观察s=1',exact:true}).click();r=(await read('guidance')).result;
    assert(r.valid_execution&&r.branches===1&&same(r.effective_noise,[1,-2,3,4])&&r.branch_sample_evaluations===16000,'exact one single branch');
    await cfg.getByRole('button',{name:'观察s=1.5',exact:true}).click();r=(await read('guidance')).result;
    assert(r.valid_execution&&r.branches===2&&same(r.effective_noise,[1.5,-3.5,4,4])&&r.branch_sample_evaluations===32000,'larger scale two branches');checks.push({mode:'guidance',exactOneSingleLargerDual:true});

    await cfg.getByRole('combobox',{name:'执行入口',exact:true}).selectOption('always-two');await cfg.getByRole('button',{name:'观察s=0',exact:true}).click();
    r=(await read('guidance')).result;assert(r.valid_execution&&same(r.effective_noise,[0,1,1,4]),'teaching three-channel algebra');
    await cfg.getByRole('combobox',{name:'参与混合的噪声通道',exact:true}).selectOption('4');r=(await read('guidance')).result;
    assert(r.valid_execution&&same(r.effective_noise,[0,1,1,-2]),'teaching four-channel zero');await shot(cfg.locator('.note'),'mobile-cfg-teaching');checks.push({mode:'guidance',teachingAlgebraSeparateFromRejectedAuthorEntry:true});await reset('guidance');

    for(const mode of ['patch','attention','modulation','gradient','budget','guidance']){
      await reset(mode);const expected=await read(mode);await w(mode).getByRole('button',{name:'复制当前记录',exact:true}).click();
      assert(same(JSON.parse(await page.evaluate(()=>navigator.clipboard.readText())),expected),'full clipboard '+mode);
      const summary=w(mode).locator('summary');await summary.focus();await summary.press('Enter');assert(await w(mode).locator('pre').isVisible(),'keyboard manual JSON '+mode);await summary.press('Enter');
      checks.push({mode,fullRecordCopied:true,manualRecordKeyboard:true,reset:true});
    }
    assert(Object.values(page.formalDitQA).every(a=>a.length===0),'diagnostics');
    return {passed:true,checks,shots,diagnostics:page.formalDitQA};
  }catch(error){return {passed:false,error:String(error),checks,shots,diagnostics:page.formalDitQA}}
}
