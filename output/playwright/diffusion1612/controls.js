async page => {
  const checks=[], w=m=>page.locator('[data-diffusion-mode="'+m+'"]'), read=async m=>JSON.parse(await w(m).locator('.raw-record pre').textContent());
  const assert=(ok,message)=>{if(!ok)throw Error(message)}, close=(a,b)=>Math.abs(a-b)<1e-9;
  const reset=async m=>w(m).getByRole('button',{name:'恢复本例',exact:true}).click();
  page.diffusionQA={errors:[],warnings:[],failed:[]};
  page.on('pageerror',e=>page.diffusionQA.errors.push(String(e)));
  page.on('console',m=>{if(['error','warning'].includes(m.type()))page.diffusionQA.warnings.push(m.text())});
  page.on('requestfailed',r=>page.diffusionQA.failed.push({url:r.url(),error:r.failure()}));
  try {
    await page.reload();await w('forward').waitFor();assert(await page.locator('[data-diffusion-mode]').count()===7,'seven rendered modes');
    let r=(await read('forward')).result;assert(close(r.x2,.46),'given two-step path');checks.push('forward baseline');
    await w('forward').getByRole('slider',{name:/给定噪声 z₁/}).press('End');r=(await read('forward')).result;assert(close(r.x2,1.9)&&close(r.covariance.markov,.288),'noise changes path not covariance');checks.push('forward independent input');
    await w('forward').getByRole('slider',{name:/每步 beta/}).press('Home');r=(await read('forward')).result;assert(!close(r.covariance.markov,.288),'beta changes distribution');checks.push('beta changes covariance');await reset('forward');
    await w('posterior').getByRole('button',{name:'观测0.45',exact:true}).click();r=(await read('posterior')).result;assert(close(r.p_plus,.8807970779778824),'posterior likelihood');checks.push('posterior .45');
    await w('posterior').getByRole('button',{name:'使用最优噪声均值',exact:true}).click();r=(await read('posterior')).result;assert(close(r.MSE,r.minimum_MSE),'minimum risk');checks.push('best prediction risk');
    const input=Number(await w('posterior').getByRole('slider',{name:/你的噪声预测/}).inputValue());assert(close(input,r.prediction),'best prediction DOM and exported value agree');checks.push('prediction slider exact state');await reset('posterior');
    await w('decoder').getByRole('button',{name:'像素0',exact:true}).click();r=(await read('decoder')).result;assert(close(r.probability,.1596060193263713)&&r.lower==='-inf','left infinite tail');checks.push('decoder left');
    await w('decoder').getByRole('button',{name:'像素255',exact:true}).click();r=(await read('decoder')).result;assert(close(r.probability,.1596060193263713)&&r.upper==='+inf','right infinite tail');checks.push('decoder right');
    await w('decoder').getByRole('slider',{name:/标准差/}).press('Home');r=(await read('decoder')).result;assert(r.std===.05&&r.probability<1e-10,'narrow distribution');checks.push('decoder narrow');await reset('decoder');
    await w('unet').getByRole('button',{name:/上行4/}).click();await w('unet').getByRole('slider',{name:/推算batch/}).press('End');r=(await read('unet')).result;assert(r.display_shape[0]===16&&r.display_shape[2]===32&&r.parameters===35746307,'shape batch');checks.push('UNet stage and batch');
    await w('unet').getByText('查看12份跳接缓存的形状',{exact:true}).click();assert(await w('unet').locator('tbody tr').count()===12,'12 skips');checks.push('UNet saved skips');await reset('unet');
    await w('sampler').getByRole('button',{name:'原例 · eta1',exact:true}).click();r=(await read('sampler')).result.given_arithmetic;assert(close(r.result,.7324141854123054),'stochastic scalar');checks.push('eta1');
    await w('sampler').getByRole('button',{name:'裁剪反例',exact:true}).click();r=(await read('sampler')).result.given_arithmetic;assert(close(r.result,.2),'clip keep');checks.push('clip keep');
    await w('sampler').getByRole('combobox',{name:'干净预测裁剪',exact:true}).selectOption('recompute');r=(await read('sampler')).result.given_arithmetic;assert(close(r.result,1.1),'clip rederive');assert(await w('sampler').getByRole('slider',{name:/给定额外噪声/}).isDisabled(),'eta0 extra noise disabled');checks.push('clip rederive and eta0');
    await w('sampler').getByText('另看固定库的时间列表观察',{exact:true}).click();await w('sampler').getByRole('combobox',{name:'已保存的Diffusers0.35.2配置',exact:true}).selectOption('ddim50-linspace');r=(await read('sampler')).result.separate_saved_library_observation;assert(r.mismatches.length===19&&r.mismatches[0].step_target===959,'saved schedule');checks.push('separate saved scheduler');await reset('sampler');
    r=(await read('evaluation')).result;assert(close(r.gaussian_distance,0)&&close(r.empirical_W2_squared,1),'moment counterexample');checks.push('moment counterexample');
    await w('evaluation').getByRole('combobox',{name:'生成侧的给定点',exact:true}).selectOption('same');r=(await read('evaluation')).result;assert(close(r.empirical_W2_squared,0),'identical points');checks.push('identical empirical points');
    await w('evaluation').getByRole('combobox',{name:'生成侧的给定点',exact:true}).selectOption('collapse');r=(await read('evaluation')).result;assert(close(r.empirical_W2_squared,2),'collapsed points');checks.push('collapsed empirical points');await reset('evaluation');
    await w('resources').getByRole('combobox',{name:'卡数 W',exact:true}).selectOption('4');await w('resources').getByRole('combobox',{name:'前向精度',exact:true}).selectOption('fp16');r=(await read('resources')).result.resource;assert(r.accumulation===2&&r.states_per_rank_bytes===714926140&&r.actual_peak_bytes===null,'world and precision');checks.push('DDP states not divided');
    await w('resources').getByRole('combobox',{name:'每卡微批 m',exact:true}).selectOption('64');r=(await read('resources')).result.resource;assert(!r.valid&&r.accumulation===null,'invalid accumulation');checks.push('invalid accumulation');
    await w('resources').getByRole('combobox',{name:'任务',exact:true}).selectOption('B2');await w('resources').getByRole('combobox',{name:'每卡微批 m',exact:true}).selectOption('8');r=(await read('resources')).result.resource;assert(r.accumulation===1&&r.states_per_rank_bytes===1018580,'B2 world4');checks.push('B2 partition');
    await w('resources').getByText('看一个不齐分组的梯度反例',{exact:true}).click();await w('resources').getByRole('checkbox').check();r=(await read('resources')).result.separate_given_gradients;assert(r.displayed.every(x=>x===1),'clip masks');checks.push('gradient clipping counterexample');await reset('resources');
    await page.context().grantPermissions(['clipboard-read','clipboard-write']);
    for(const m of ['forward','posterior','decoder','unet','sampler','evaluation','resources']){
      await w(m).getByRole('button',{name:'复制计算记录',exact:true}).click();
      const clipboard=await page.evaluate(()=>navigator.clipboard.readText());
      assert(JSON.stringify(JSON.parse(clipboard))===JSON.stringify(await read(m)),'complete clipboard '+m);checks.push('clipboard '+m);
    }
    return {passed:true,checks,diagnostics:page.diffusionQA};
  }catch(error){return {passed:false,error:String(error),checks,diagnostics:page.diffusionQA}}
}
