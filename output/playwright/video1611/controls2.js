async page => {
  const w=m=>page.locator('[data-video-mode="'+m+'"]'),read=async m=>JSON.parse(await w(m).locator('.raw-record pre').textContent());
  const checks=[],assert=(ok,message)=>{if(!ok)throw Error(message)};
  async function range(el,value){await el.focus();await el.press('Home');const min=Number(await el.getAttribute('min')),step=Number(await el.getAttribute('step'));for(let i=min;i<value;i+=step)await el.press('ArrowRight')}
  try{
    let r=(await read('budget')).result;assert(r.visual_tokens===200704&&r.planned_sequence===203264&&r.fits_budget,'budget baseline');checks.push({budget:r});
    await w('budget').getByRole('combobox',{name:'采样帧数',exact:true}).selectOption('7');r=(await read('budget')).result;assert(r.padded_frames===8&&r.visual_tokens===784,'odd padding');checks.push({odd:r.padded_frames});
    await w('budget').getByRole('combobox',{name:'采样帧数',exact:true}).selectOption('7200');r=(await read('budget')).result;assert(r.visual_tokens===705600&&!r.fits_budget,'large video');const bytes=r.KV_bytes;checks.push({over:r});
    await w('budget').getByRole('combobox',{name:'同长请求数',exact:true}).selectOption('4');r=(await read('budget')).result;assert(BigInt(r.KV_bytes)===4n*BigInt(bytes)&&r.planned_sequence===708160,'batch cache only');checks.push({batch4:r.KV_bytes});
    await w('budget').getByRole('combobox',{name:'每帧高 × 宽',exact:true}).selectOption('896');r=(await read('budget')).result;assert(r.visual_tokens===2822400,'spatial quadratic');checks.push({side896:r.visual_tokens});
    await w('budget').getByRole('combobox',{name:'采样帧数',exact:true}).selectOption('2048');await w('budget').getByRole('combobox',{name:'同长请求数',exact:true}).selectOption('1');await w('budget').getByRole('combobox',{name:'每帧高 × 宽',exact:true}).selectOption('448');
    await range(w('budget').getByRole('slider',{name:/文字与其他标记/}),0);await range(w('budget').getByRole('slider',{name:/生成预留/}),0);r=(await read('budget')).result;assert(r.KV_GiB==='343/16','visual only exact budget');checks.push({visualOnly:r.KV_GiB});
    await range(w('budget').getByRole('slider',{name:/文字与其他标记/}),2048);await range(w('budget').getByRole('slider',{name:/生成预留/}),512);

    for(const [name,full,coverage,conditional] of [['900条可解析','1/3','1','1/3'],['600条不可解析','1/3','1/3','1'],['全部不可解析','0','0',null]]){
      await w('denominator').getByRole('button',{name,exact:true}).click();r=(await read('denominator')).result.score;
      assert(r.full_accuracy===full&&r.parse_coverage===coverage&&r.conditional_accuracy===conditional,name);checks.push({denominator:name,result:r});
    }
    for(const [name,strict,legacy] of [['A','A','A'],['Best answer: D',null,'B'],['After reviewing, I choose D.',null,'A'],['a',null,'']]){
      await w('denominator').getByRole('button',{name,exact:true}).click();r=(await read('denominator')).result;assert(r.strict_answer===strict&&r.saved_legacy_observation.actual===legacy,name);checks.push({parser:name,strict,legacy});
    }
    await w('denominator').getByRole('textbox').fill('  D  ');r=(await read('denominator')).result;assert(r.strict_answer==='D'&&r.saved_legacy_observation===null,'unrecorded not inferred');checks.push({strictWhitespace:r.strict_answer,saved:null});
    await w('denominator').getByRole('button',{name:'600条不可解析',exact:true}).click();await w('denominator').getByRole('button',{name:'Best answer: D',exact:true}).click();

    r=(await read('metrics')).result;assert(r.interval.iou==='3/5'&&r.recall.recall==='1/3','metric baseline');checks.push({interval:r.interval,recall:r.recall.recall});
    await w('metrics').getByRole('combobox',{name:'检查前K个',exact:true}).selectOption('2');r=(await read('metrics')).result;assert(r.recall.recall==='2/3','K2');checks.push({k2:r.recall.recall});
    await w('metrics').getByRole('checkbox',{name:/改用严格大于/}).check();r=(await read('metrics')).result;assert(r.recall.recall==='1/3','strict threshold');checks.push({strict:r.recall.recall});await w('metrics').getByRole('checkbox',{name:/改用严格大于/}).uncheck();
    await range(w('metrics').getByRole('slider',{name:/预测终点/}),3000);r=(await read('metrics')).result;assert(r.interval.iou===null&&r.interval.status==='invalid_interval','zero interval');checks.push({zero:r.interval});
    await range(w('metrics').getByRole('slider',{name:/预测起点/}),0);await range(w('metrics').getByRole('slider',{name:/预测终点/}),1000);r=(await read('metrics')).result;assert(r.interval.iou==='0'&&r.interval.status==='valid','disjoint');checks.push({disjoint:r.interval});
    await range(w('metrics').getByRole('slider',{name:/预测起点/}),3000);await range(w('metrics').getByRole('slider',{name:/预测终点/}),7000);
    await w('metrics').getByRole('button',{name:'评价0.4 · NMS0.35',exact:true}).click();r=(await read('metrics')).result.nms;assert(!r.hit&&r.keep.length===1,'coupled .4');checks.push({nms04:r});
    await w('metrics').getByRole('button',{name:'评价0.5 · NMS0.45',exact:true}).click();r=(await read('metrics')).result.nms;assert(r.hit&&r.keep.length===2,'coupled .5');checks.push({nms05:r});
    await w('metrics').getByRole('checkbox',{name:/NMS门槛跟随/}).uncheck();r=(await read('metrics')).result.nms;assert(!r.hit&&r.nms_threshold==='7/20','fixed nms');checks.push({fixed:r});await w('metrics').getByRole('checkbox',{name:/NMS门槛跟随/}).check();
    return {passed:true,checks,diagnostics:page.videoQA};
  }catch(error){return {passed:false,error:String(error),checks,diagnostics:page.videoQA}}
}
