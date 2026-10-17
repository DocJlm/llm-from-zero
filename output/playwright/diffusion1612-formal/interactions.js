async page => {
  const checks=[],w=m=>page.locator('[data-diffusion-mode="'+m+'"]'),assert=(ok,m)=>{if(!ok)throw Error(m)},close=(a,b)=>Math.abs(a-b)<1e-9;
  const read=async m=>JSON.parse(await w(m).locator('.raw-record pre').textContent());
  try {
    await w('forward').getByRole('slider',{name:/给定噪声 z₁/}).press('End');let r=(await read('forward')).result;assert(close(r.x2,1.9),'forward hydration');checks.push('forward keyboard changes output');
    await w('posterior').getByRole('button',{name:'观测0.45',exact:true}).click();r=(await read('posterior')).result;assert(close(r.p_plus,.8807970779778824),'posterior hydration');checks.push('posterior preset');
    await w('decoder').getByRole('button',{name:'像素0',exact:true}).click();r=(await read('decoder')).result;assert(r.lower==='-inf'&&close(r.probability,.1596060193263713),'decoder tail');checks.push('decoder tail');
    await w('unet').getByRole('slider',{name:/推算batch/}).press('End');r=(await read('unet')).result;assert(r.display_shape[0]===16,'UNet batch');checks.push('UNet batch');
    await w('sampler').getByRole('button',{name:'原例 · eta1',exact:true}).click();r=(await read('sampler')).result.given_arithmetic;assert(close(r.result,.7324141854123054),'sampler eta');checks.push('sampler eta');
    await w('evaluation').getByRole('combobox',{name:'生成侧的给定点',exact:true}).selectOption('same');r=(await read('evaluation')).result;assert(close(r.empirical_W2_squared,0),'evaluation controls');checks.push('evaluation point set');
    await w('resources').getByRole('combobox',{name:'卡数 W',exact:true}).selectOption('4');r=(await read('resources')).result.resource;assert(r.accumulation===2&&r.states_per_rank_bytes===714926140,'resources partition');checks.push('resource partition');
    await w('resources').getByRole('button',{name:'复制计算记录',exact:true}).click();const clipboard=await page.evaluate(()=>navigator.clipboard.readText());assert(JSON.stringify(JSON.parse(clipboard))===JSON.stringify(await read('resources')),'complete clipboard');checks.push('copy complete record');
    for(const mode of ['forward','posterior','decoder','unet','sampler','evaluation','resources'])await w(mode).getByRole('button',{name:'恢复本例',exact:true}).click();
    assert(close((await read('forward')).result.x2,.46),'forward reset');assert(close((await read('posterior')).result.p_plus,.5),'posterior reset');checks.push('all seven reset actions');
    assert(Object.values(page.formalDiffusionQA).every(a=>a.length===0),'diagnostics');
    return {passed:true,checks,diagnostics:page.formalDiffusionQA};
  }catch(error){return {passed:false,error:String(error),checks,diagnostics:page.formalDiffusionQA}}
}
