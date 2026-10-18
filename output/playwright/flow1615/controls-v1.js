async page => {
  const modes=['path','average','convert','coupling','solver','denominator'],checks=[];
  const w=m=>page.locator('[data-flow-mode="'+m+'"]'),read=async m=>JSON.parse(await w(m).locator('.raw-record pre').textContent());
  const reset=async m=>w(m).getByRole('button',{name:'复位本例',exact:true}).click();
  const assert=(ok,message)=>{if(!ok)throw Error(message)},near=(a,b)=>Math.abs(a-b)<1e-9,same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
  page.flowQA={errors:[],warnings:[],failed:[]};
  page.on('pageerror',e=>page.flowQA.errors.push(String(e)));
  page.on('console',m=>{if(['error','warning'].includes(m.type()))page.flowQA.warnings.push(m.text())});
  page.on('requestfailed',r=>page.flowQA.failed.push({url:r.url(),error:r.failure()}));
  try {
    await page.setViewportSize({width:1440,height:1000});await page.reload();await w('path').waitFor();
    assert(await page.locator('[data-flow-mode]').count()===6,'six modes rendered');checks.push('six component instances');
    const identity=await page.locator('[data-flow-mode]').evaluateAll(nodes=>nodes.map(e=>({mode:e.dataset.flowMode,label:e.getAttribute('aria-labelledby'),title:e.querySelector('h3').id,titleText:e.querySelector('h3').textContent,inputs:[...e.querySelectorAll('input,select')].map(i=>({id:i.id,labels:i.labels.length}))})));
    assert(identity.every(r=>r.label===r.title&&r.inputs.every(i=>i.id&&i.labels===1)),'section and control label associations');
    const ids=await page.locator('[id]').evaluateAll(ns=>ns.map(n=>n.id));assert(new Set(ids).size===ids.length,'unique IDs');checks.push('unique IDs and input labels');
    let r=(await read('path')).result;assert(same(r.current,[1.5,0,.5,2]),'four-coordinate baseline');checks.push('path initial values');
    await w('path').getByRole('combobox',{name:'时钟关系',exact:true}).selectOption('square');r=(await read('path')).result;
    assert(near(r.t,1/16)&&same(r.clock_velocity,[-1,2,1,-2]),'square clock chain rule');checks.push('square clock derivative');
    await w('path').getByRole('combobox',{name:'时钟关系',exact:true}).selectOption('reverse');r=(await read('path')).result;
    assert(same(r.clock_velocity,[2,-4,-2,4]),'reverse signs');checks.push('reverse clock signs');
    await w('path').getByRole('combobox',{name:'条件路径',exact:true}).selectOption('cosine');
    await w('path').getByRole('slider',{name:/读者时钟/}).press('End');r=(await read('path')).result;
    assert(r.actual_h===0&&r.t===0&&r.local_error===0,'endpoint stops');checks.push('curved reversed path endpoint stop');
    await w('path').getByRole('slider',{name:/读者时钟/}).press('ArrowLeft');r=(await read('path')).result;
    assert(near(r.actual_h,.01),'actual remaining step');checks.push('remaining step displayed');await reset('path');

    await w('average').getByRole('button',{name:'把预测改为条件平均',exact:true}).click();r=(await read('average')).result;
    assert(r.prediction===1&&r.expected_loss===3&&r.excess_loss===0,'irreducible loss at optimum');checks.push('conditional mean action');
    await w('average').getByRole('slider',{name:/标签\+2的概率/}).press('Home');
    await w('average').getByRole('button',{name:'把预测改为条件平均',exact:true}).click();r=(await read('average')).result;
    assert(r.prediction===-2&&r.expected_loss===0,'degenerate posterior');checks.push('probability endpoint');
    await w('average').getByRole('slider',{name:/当前预测/}).press('End');assert((await read('average')).result.expected_loss===36,'full prediction range');checks.push('large prediction loss');await reset('average');

    await w('convert').getByRole('combobox',{name:'原生预测对象',exact:true}).selectOption('data');r=(await read('convert')).result;
    assert(near(r.converted_velocity,14/3)&&near(r.velocity_squared_error,4/9),'data conversion');checks.push('data conversion arithmetic');
    await w('convert').getByRole('slider',{name:/时间 t/}).press('End');r=(await read('convert')).result;
    assert(!r.valid&&r.converted_velocity===null&&(await w('convert').getByRole('status').first().textContent()).includes('sigma=0'),'singular data endpoint visible');checks.push('data singularity shown');
    await w('convert').getByRole('combobox',{name:'原生预测对象',exact:true}).selectOption('noise');assert((await read('convert')).result.valid,'noise valid at1');
    await w('convert').getByRole('slider',{name:/时间 t/}).press('Home');assert(!(await read('convert')).result.valid,'noise invalid at0');checks.push('opposite endpoint validity');
    await w('convert').getByRole('combobox',{name:'原生预测对象',exact:true}).selectOption('velocity');
    await w('convert').getByRole('combobox',{name:'转换所用路径',exact:true}).selectOption('cosine');r=(await read('convert')).result;
    assert(r.valid&&near(r.true_velocity,3*Math.PI/2)&&r.squared_error_weight===1,'cosine endpoint derivative');checks.push('cosine derivative and direct output');await reset('convert');

    assert(await w('coupling').getByRole('slider',{name:/给定教师偏差/}).isDisabled(),'inactive teacher slider');
    assert((await read('coupling')).result.total_squared_cost===68,'fixed pairing');
    await w('coupling').getByRole('combobox',{name:'端点怎样配对',exact:true}).selectOption('optimal');assert((await read('coupling')).result.total_squared_cost===36,'optimal pairing');checks.push('fixed versus optimal pairing');
    await w('coupling').getByRole('combobox',{name:'端点怎样配对',exact:true}).selectOption('teacher');r=(await read('coupling')).result;
    assert(r.total_squared_cost===49&&r.endpoint_mean_error===.5&&!(await w('coupling').getByRole('slider',{name:/给定教师偏差/}).isDisabled()),'teacher controls');checks.push('teacher bias kept');
    await w('coupling').getByRole('slider',{name:/给定教师偏差/}).press('Home');
    await w('coupling').getByRole('slider',{name:/条件线段时间/}).press('End');r=(await read('coupling')).result;
    assert(r.bias===-.5&&r.total_squared_cost===25&&same(r.current,r.paired_target),'negative bias endpoints');checks.push('teacher input and endpoint plot');await reset('coupling');

    await w('solver').getByRole('combobox',{name:'每种方法的NFE',exact:true}).selectOption('64');
    await w('solver').getByRole('slider',{name:/第一坐标速度偏差/}).press('Home');
    for(let i=0;i<14;i++)await w('solver').getByRole('slider',{name:/第一坐标速度偏差/}).press('ArrowRight');
    await w('solver').getByRole('combobox',{name:'图中观察的方法',exact:true}).selectOption('rk4');r=await read('solver');
    const rk=r.result.rows.find(x=>x.method==='rk4');
    assert(near(r.inputs.bias,.2)&&r.result.total_field_calls===192&&rk.solver_error<3e-7&&rk.total_error>.249,'biased solve');checks.push('equal NFE and persistent field bias');
    assert((await w('solver').getByRole('img').getAttribute('aria-label')).includes('rk4'),'plot selected method');checks.push('selected trajectory has accessible description');
    await w('solver').getByRole('combobox',{name:'每种方法的NFE',exact:true}).selectOption('128');assert((await read('solver')).result.rows.every(x=>x.nfe===128),'highest NFE');checks.push('maximum budget stable');await reset('solver');

    const baseline=(await read('denominator')).result.global_gradient;
    await w('denominator').getByRole('combobox',{name:'rank数 W',exact:true}).selectOption('8');
    await w('denominator').getByRole('combobox',{name:'每rank微批容量',exact:true}).selectOption('4');r=(await read('denominator')).result;
    assert(near(r.averaged_rank_gradient,baseline)&&r.slots===64&&r.masked_slots===11,'world/micro preserves gradient');checks.push('rank and microbatch invariance');
    await w('denominator').getByRole('slider',{name:/全局有效样本/}).press('Home');r=(await read('denominator')).result;
    assert(r.ranks.filter(x=>x.count===0).length===7&&r.global_gradient===4&&r.averaged_rank_gradient===4,'empty ranks');checks.push('empty-rank contributions');
    await w('denominator').getByRole('slider',{name:/返回有效输出/}).press('Home');r=(await read('denominator')).result;
    assert(r.success===0&&r.returned_success_rate===null&&r.planned_success_rate===0&&await w('denominator').getByRole('slider',{name:/其中满足条件/}).isDisabled(),'zero returned');checks.push('failure denominator and success clamp');
    await w('denominator').getByRole('slider',{name:/返回有效输出/}).press('End');
    await w('denominator').getByRole('slider',{name:/其中满足条件/}).press('End');r=(await read('denominator')).result;
    assert(r.planned_success_rate===1&&r.returned_success_rate===1,'full success');checks.push('success slider bounds recover');await reset('denominator');

    await page.context().grantPermissions(['clipboard-read','clipboard-write']);
    for(const m of modes){
      const summary=w(m).locator('.raw-record summary');await summary.focus();await summary.press('Enter');
      assert(await w(m).locator('.raw-record').evaluate(e=>e.open),'keyboard opens record '+m);
      const expected=await w(m).locator('.raw-record pre').textContent();await w(m).getByRole('button',{name:'复制当前记录',exact:true}).click();
      const text=await page.evaluate(()=>navigator.clipboard.readText());assert(text===expected,'clipboard matches '+m);
      const record=JSON.parse(text);assert(record.mode===m&&record.model_runs===0&&record.sources.length===5,'record scope '+m);
      await summary.focus();await summary.press('Enter');checks.push('keyboard record and real clipboard '+m);
    }
    assert(!page.flowQA.errors.length&&!page.flowQA.warnings.length&&!page.flowQA.failed.length,'clean runtime diagnostics');
    return {passed:true,checks,identity,diagnostics:page.flowQA,scope:'actual local browser controls and complete exported record; no full chapter acceptance'};
  }catch(error){return {passed:false,checks,error:String(error),diagnostics:page.flowQA}}
}
