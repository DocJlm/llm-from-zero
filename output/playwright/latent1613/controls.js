async page => {
  const checks=[],modes=['size','collision','scale','attention','guidance','cost'];
  const w=m=>page.locator('[data-latent-mode="'+m+'"]');
  const read=async m=>JSON.parse(await w(m).locator('.raw-record pre').textContent());
  const reset=async m=>w(m).getByRole('button',{name:'恢复本例',exact:true}).click();
  const assert=(ok,message)=>{if(!ok)throw Error(message)},close=(a,b)=>Math.abs(a-b)<1e-9;
  page.latentQA={errors:[],warnings:[],failed:[]};
  page.on('pageerror',e=>page.latentQA.errors.push(String(e)));
  page.on('console',m=>{if(['error','warning'].includes(m.type()))page.latentQA.warnings.push(m.text())});
  page.on('requestfailed',r=>page.latentQA.failed.push({url:r.url(),error:r.failure()}));
  try {
    await page.setViewportSize({width:1440,height:1000});await page.reload();await w('size').waitFor();
    assert(await page.locator('[data-latent-mode]').count()===6,'six rendered modes');
    let r=(await read('size')).result;assert(r.position_ratio===64&&r.scalar_ratio===48&&r.byte_ratio===12,'size baseline');checks.push('size baseline');
    await w('size').getByRole('button',{name:'Lab109 B形状',exact:true}).click();r=(await read('size')).result;assert(r.position_ratio===16&&r.scalar_ratio===12&&r.byte_ratio===3,'B shape');checks.push('size B');
    await w('size').getByRole('button',{name:'空间小，字节反而多',exact:true}).click();r=(await read('size')).result;assert(r.position_ratio===4&&r.byte_ratio===.1875,'larger latent storage');checks.push('size counterexample');
    await w('size').getByRole('combobox',{name:'像素存储',exact:true}).selectOption('4');r=(await read('size')).result;assert(r.byte_ratio===.75,'pixel dtype');checks.push('size dtype');await reset('size');
    r=(await read('collision')).result;assert(r.deterministic_risk===1&&r.independent_correct_sampler_risk===2,'collision baseline');checks.push('collision risk');
    await w('collision').getByRole('slider',{name:/A出现的概率/}).press('Home');r=(await read('collision')).result;assert(r.minimum_risk===0&&r.independent_correct_sampler_risk===0,'degenerate prior');checks.push('collision degenerate');
    await w('collision').getByRole('slider',{name:/A出现的概率/}).press('ArrowRight');
    await w('collision').getByRole('button',{name:'用条件均值解码',exact:true}).click();r=(await read('collision')).result;
    assert(close(r.deterministic_risk,r.minimum_risk)&&close(Number(await w('collision').getByRole('slider',{name:/解码输出/}).inputValue()),r.prediction[0]),'exact mean slider and record');checks.push('collision mean DOM');
    await w('collision').getByRole('button',{name:'总是输出A',exact:true}).click();r=(await read('collision')).result;assert(close(r.deterministic_risk,3.8)&&r.legal_prediction,'always A at p.05');checks.push('collision legal versus risk');await reset('collision');
    r=(await read('scale')).result;assert(close(r.variance_SNR,16/9)&&close(r.recovered_u,2),'scale baseline');checks.push('scale baseline');
    await w('scale').getByRole('slider',{name:/潜尺度/}).press('End');r=(await read('scale')).result;assert(close(r.variance_SNR,256/9)&&close(r.recovered_u,2)&&close(r.wrong_unscaled_decoder_input,8),'scale 4');checks.push('scale inverse');
    await w('scale').getByRole('slider',{name:/累积 alpha/}).press('Home');r=(await read('scale')).result;assert(close(r.noise_variance,.99)&&close(r.variance_SNR,16/99),'alpha endpoint');checks.push('scale noise');await reset('scale');
    r=(await read('attention')).result;assert(close(r.output[0][0],.25)&&close(r.output[1][1],.75),'attention baseline');checks.push('attention baseline');
    await w('attention').getByRole('combobox',{name:'可读条件',exact:true}).selectOption('first-two');r=(await read('attention')).result;assert(close(r.output[0][0],2/3),'masked normalization');checks.push('attention mask');
    await w('attention').getByRole('checkbox').check();r=(await read('attention')).result;assert(r.order.join()==='2,0,1'&&r.weights[0][0]===0&&close(r.output[0][0],2/3),'mask moves with K/V');checks.push('attention paired permutation');
    await w('attention').getByRole('combobox',{name:'可读条件',exact:true}).selectOption('first');await w('attention').getByRole('slider',{name:/查询倍率/}).press('End');r=(await read('attention')).result;assert(r.output[0][0]===1&&r.output[1][1]===0,'one key');checks.push('attention one key');
    await w('attention').getByRole('combobox',{name:'可读条件',exact:true}).selectOption('none');r=(await read('attention')).result;assert(!r.valid&&r.output===null&&await w('attention').getByRole('status').isVisible(),'all masked explicit undefined');checks.push('attention no keys');await reset('attention');
    for(const s of [0,1,4]){await w('guidance').getByRole('button',{name:'s='+s,exact:true}).click();r=(await read('guidance')).result;assert(r.scale_w===s-1&&close(r.mixed[0],.8-.6*s)&&close(r.mixed[1],.1-.5*s),'CFG '+s)}checks.push('CFG endpoints and extrapolation');
    await w('guidance').getByRole('slider',{name:/混合强度/}).press('End');r=(await read('guidance')).result;assert(close(r.mixed[0],-2.2)&&close(r.mixed[1],-2.4),'CFG last endpoint');checks.push('CFG keyboard');await reset('guidance');
    r=(await read('cost')).result;assert(r.branch_sample_evaluations===960&&r.batch_network_calls===80&&r.per_rank_specified_state_bytes===7158380,'cost baseline');checks.push('cost baseline');
    await w('cost').getByRole('combobox',{name:'推理每批图片数',exact:true}).selectOption('10');r=(await read('cost')).result;assert(r.last_batch_images===4&&r.batch_network_calls===60&&r.branch_sample_evaluations===960,'tail batch');checks.push('cost tail');
    await w('cost').getByRole('combobox',{name:'采样引导s',exact:true}).selectOption('1');r=(await read('cost')).result;assert(r.branch_sample_evaluations===480&&r.batch_network_calls===60,'single branch');checks.push('cost one branch');
    await w('cost').getByRole('combobox',{name:'每进程微批m',exact:true}).selectOption('8');r=(await read('cost')).result;assert(!r.valid_accumulation&&r.accumulation===null&&await w('cost').getByRole('status').isVisible(),'invalid accumulation');checks.push('cost invalid batch');
    await w('cost').getByRole('combobox',{name:'路线',exact:true}).selectOption('PIX');r=(await read('cost')).result;assert(r.first_stage_planned_updates===0&&r.per_image_decodes===0&&r.measured_peak_memory_bytes===null,'pixel and measurements');checks.push('cost pixel');await reset('cost');
    await page.context().grantPermissions(['clipboard-read','clipboard-write']);
    for(const m of modes){
      const expected=await read(m);await w(m).getByRole('button',{name:'复制计算记录',exact:true}).click();
      const copied=await page.evaluate(()=>navigator.clipboard.readText());assert(JSON.stringify(JSON.parse(copied))===JSON.stringify(expected),'copy '+m);
      await w(m).locator('summary').click();assert(await w(m).locator('pre').isVisible(),'manual record '+m);await w(m).locator('summary').click();checks.push('complete copy '+m);
    }
    const ids=await page.locator('[id]').evaluateAll(nodes=>nodes.map(n=>n.id));assert(new Set(ids).size===ids.length,'unique ids');checks.push('unique ids');
    assert(!page.latentQA.errors.length&&!page.latentQA.warnings.length&&!page.latentQA.failed.length,'runtime diagnostics');
    return {passed:true,checks,diagnostics:page.latentQA,scope:'isolated six-component fixture; no formal chapter or model execution'};
  } catch(error){return {passed:false,checks,error:String(error),diagnostics:page.latentQA};}
}
