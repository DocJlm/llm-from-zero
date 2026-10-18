async page => {
  const checks=[],modes=['patch','attention','modulation','gradient','budget','guidance'];
  const w=m=>page.locator('[data-dit-mode="'+m+'"]');
  const read=async m=>JSON.parse(await w(m).locator('.raw-record pre').textContent());
  const reset=async m=>w(m).getByRole('button',{name:'复位本例',exact:true}).click();
  const assert=(ok,message)=>{if(!ok)throw Error(message)},same=(a,b)=>JSON.stringify(a)===JSON.stringify(b),near=(a,b)=>Math.abs(a-b)<1e-10;
  page.ditQA={errors:[],warnings:[],failed:[]};
  page.on('pageerror',e=>page.ditQA.errors.push(String(e)));
  page.on('console',m=>{if(['error','warning'].includes(m.type()))page.ditQA.warnings.push(m.text())});
  page.on('requestfailed',r=>page.ditQA.failed.push({url:r.url(),error:r.failure()}));
  try {
    await page.setViewportSize({width:1440,height:1000});await page.reload();await w('patch').waitFor();
    assert(await page.locator('[data-dit-mode]').count()===6,'six rendered modes');checks.push('six component instances');
    let r=(await read('patch')).result;assert(r.mismatches===0&&r.tokens===4,'patch baseline');checks.push('patch exact inverse');
    await w('patch').getByRole('checkbox').check();r=(await read('patch')).result;
    assert(r.mismatches===24&&await w('patch').locator('.matrix .wrong').count()===12,'wrong channel order visible');checks.push('wrong order marks visible cells');
    await w('patch').getByRole('combobox',{name:'查看通道',exact:true}).selectOption('1');assert((await w('patch').locator('.grids h4').first().textContent()).includes('通道1'),'channel switch');checks.push('channel display');
    await w('patch').getByRole('combobox',{name:'选中哪一块（从0计）',exact:true}).selectOption('3');
    await w('patch').getByRole('combobox',{name:'patch边长',exact:true}).selectOption('4');
    r=await read('patch');assert(r.input.selected===0&&r.result.mismatches===30,'selection reset on larger patch');checks.push('patch selection bounds reset');
    await w('patch').getByRole('combobox',{name:'patch边长',exact:true}).selectOption('1');assert((await read('patch')).result.mismatches===0,'p1 degenerate order');checks.push('single-pixel degeneracy');await reset('patch');

    const reference=(await read('attention')).result.outputs_by_original_id;
    await w('attention').getByRole('combobox',{name:'重排方式',exact:true}).selectOption('paired');
    let moved=(await read('attention')).result.outputs_by_original_id;assert(moved.flat().every((x,i)=>near(x,reference.flat()[i])),'paired positions');checks.push('paired position invariance');
    await w('attention').getByRole('combobox',{name:'重排方式',exact:true}).selectOption('reassign');moved=(await read('attention')).result.outputs_by_original_id;
    assert(moved.flat().some((x,i)=>Math.abs(x-reference.flat()[i])>.01),'new slot positions change outputs');checks.push('reassigned positions change output');
    await w('attention').getByRole('checkbox',{name:'加入二维位置向量',exact:true}).uncheck();const without=(await read('attention')).result.outputs_by_original_id;
    await w('attention').getByRole('combobox',{name:'重排方式',exact:true}).selectOption('none');moved=(await read('attention')).result.outputs_by_original_id;
    assert(moved.flat().every((x,i)=>near(x,without.flat()[i])),'no positional reassignment effect');checks.push('without-position permutation');
    await w('attention').getByRole('slider',{name:/Q倍率/}).press('End');await w('attention').getByRole('combobox',{name:'观察哪个原输入',exact:true}).selectOption('3');
    assert((await read('attention')).input.focus===3&&(await w('attention').getByRole('img').getAttribute('aria-label')).includes('原输入3'),'selected query and keyboard focus');checks.push('query selection and range keyboard');await reset('attention');

    await w('modulation').getByRole('combobox',{name:'LN稳定项',exact:true}).selectOption('0');r=(await read('modulation')).result;
    assert(same(r.rows.map(x=>x.output),[[.125,3],[1.125,6]])&&(await w('modulation').locator('.stats').textContent()).includes('(-3.5, -1)'),'modulation hand case');checks.push('modulation hand values rendered');
    await w('modulation').getByRole('button',{name:'两门归零',exact:true}).click();r=(await read('modulation')).result;
    assert(same(r.rows.map(x=>x.output),[[1,3],[2,6]])&&same(r.summed_output_gate_gradient,[-3.5,-1]),'zero gate own gradient');checks.push('zero gate keeps derivative');
    await w('modulation').getByRole('button',{name:'让第一维的 1+s₀=0',exact:true}).click();
    await w('modulation').getByRole('slider',{name:/第一维平移/}).press('End');r=(await read('modulation')).result;
    assert(r.rows.every(x=>x.modulated[0]===2),'scale cancellation and shift');checks.push('broadcast scale and shift keyboard');await reset('modulation');

    await w('gradient').getByRole('button',{name:'第3轮',exact:true}).click();r=await read('gradient');
    assert(r.input.displayed_step===3&&(await w('gradient').locator('table').textContent()).includes('-0.57055664'),'third gradient rendered');checks.push('third-step gradient table');
    await w('gradient').getByRole('combobox',{name:'初始输出头w',exact:true}).selectOption('0.25');r=(await read('gradient')).result;
    assert(r.trace[0].gradients[1]!==0&&r.trace[0].gradients[2]===0,'nonzero head opens gate only');checks.push('initial head control');
    await w('gradient').getByRole('combobox',{name:'初始残差门g',exact:true}).selectOption('0.25');
    await w('gradient').getByRole('combobox',{name:'学习率',exact:true}).selectOption('0.1');
    await w('gradient').getByRole('combobox',{name:'演算轮数',exact:true}).selectOption('6');
    await w('gradient').getByRole('button',{name:'第6轮',exact:true}).click();r=await read('gradient');
    assert(r.result.trace[0].gradients[2]!==0&&r.result.rate===.1&&r.result.trace.length===6&&r.input.displayed_step===6,'nonzero both and six stages');checks.push('gate rate and six-step controls');await reset('gradient');

    await w('budget').getByRole('combobox',{name:'选择骨干',exact:true}).selectOption('D64-L4-P1');r=(await read('budget')).result;
    assert(r.parameter_ratio<1&&r.MAC_ratio>4&&(await w('budget').locator('.stats strong').nth(2).textContent())==='926','patch budget ratios');checks.push('real budget ratios rendered');
    await w('budget').getByRole('combobox',{name:'前向显示单位',exact:true}).selectOption('2');
    assert((await w('budget').locator('table').textContent()).includes('29,679,616')&&(await read('budget')).result.equal_principal_budget_updates===926,'unit conversion not clock change');checks.push('display units preserve budget');
    await w('budget').getByRole('combobox',{name:'选择骨干',exact:true}).selectOption('U32-LAT');r=(await read('budget')).result;
    assert(r.equal_principal_budget_updates===1891&&r.actual_time===null,'U-Net comparison and unknown time');checks.push('U-Net comparison');await reset('budget');

    r=(await read('guidance')).result;assert(r.actual_images===64&&r.branch_sample_evaluations===32000&&(await w('guidance').locator('.stats').textContent()).includes('32,000'),'guidance counts');checks.push('sampling counts rendered');
    await w('guidance').getByRole('button',{name:'观察s=0',exact:true}).click();r=(await read('guidance')).result;
    assert(r.branches===1&&same(r.effective_noise,[1,-2,3,4])&&(await w('guidance').locator('.note').textContent()).includes('只算条件分支'),'author zero is conditional');checks.push('author branch decision at zero');
    await w('guidance').getByRole('combobox',{name:'执行入口',exact:true}).selectOption('always-two');r=(await read('guidance')).result;
    assert(same(r.effective_noise,[0,1,1,4])&&r.branches===2,'three channel scale zero');checks.push('forced three-channel mixing');
    await w('guidance').getByRole('combobox',{name:'参与混合的噪声通道',exact:true}).selectOption('4');assert(same((await read('guidance')).result.effective_noise,[0,1,1,-2]),'all channel unconditional');checks.push('four-channel zero endpoint');
    await w('guidance').getByRole('slider',{name:/CFG强度/}).press('End');
    await w('guidance').getByRole('combobox',{name:'请求图数',exact:true}).selectOption('50000');
    await w('guidance').getByRole('combobox',{name:'每进程批量',exact:true}).selectOption('16');
    await w('guidance').getByRole('combobox',{name:'采样更新次数',exact:true}).selectOption('1000');r=(await read('guidance')).result;
    assert(r.actual_images===50048&&r.network_calls===3128000&&r.branch_sample_evaluations===100096000,'large tail');checks.push('large count without model work');
    await w('guidance').getByRole('combobox',{name:'进程数',exact:true}).selectOption('1');assert((await read('guidance')).result.actual_images===50000,'one rank exact division');checks.push('world-size tail change');await reset('guidance');

    await page.context().grantPermissions(['clipboard-read','clipboard-write']);
    for(const m of modes){
      const expected=await read(m);await w(m).getByRole('button',{name:'复制当前记录',exact:true}).click();
      const copied=JSON.parse(await page.evaluate(()=>navigator.clipboard.readText()));assert(same(copied,expected),'clipboard '+m);
      const summary=w(m).locator('summary');await summary.focus();await summary.press('Enter');assert(await w(m).locator('pre').isVisible(),'manual record '+m);await summary.press('Enter');
      assert((await w(m).locator('.copy-status').textContent()).includes('已复制'),'copy status '+m);checks.push('clipboard and keyboard manual record '+m);
    }
    const ids=await page.locator('[id]').evaluateAll(nodes=>nodes.map(n=>n.id));assert(new Set(ids).size===ids.length,'unique ids');checks.push('unique instance IDs');
    const labelled=await page.locator('.dit-lab input,.dit-lab select').evaluateAll(nodes=>nodes.every(e=>e.labels?.length>0));assert(labelled,'accessible control labels');checks.push('all controls labelled');
    assert(!page.ditQA.errors.length&&!page.ditQA.warnings.length&&!page.ditQA.failed.length,'runtime diagnostics');
    return {passed:true,checks,diagnostics:page.ditQA,scope:'isolated six-component fixture; no formal chapter or model execution'};
  }catch(error){return {passed:false,checks,error:String(error),diagnostics:page.ditQA};}
}
