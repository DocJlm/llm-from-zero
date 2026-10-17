async page => {
  const w=m=>page.locator('[data-video-mode="'+m+'"]'), read=async m=>JSON.parse(await w(m).locator('.raw-record pre').textContent());
  const checks=[], assert=(ok,message)=>{if(!ok)throw Error(message)};
  async function range(el,value){await el.focus();await el.press('Home');const min=Number(await el.getAttribute('min')),step=Number(await el.getAttribute('step'));for(let i=min;i<value;i+=step)await el.press('ArrowRight')}
  try{
    await w('sampling').getByRole('button',{name:'原例4槽',exact:true}).click();
    let r=(await read('sampling')).result.batch;
    assert(r.query_count===4&&r.successes===4&&r.lamp_evidence==='unobserved','4slots');checks.push({four:r.frames});
    await w('sampling').getByRole('button',{name:'增加到8槽',exact:true}).click();
    r=(await read('sampling')).result.batch;assert(r.query_count===8&&r.lamp_evidence==='observed','8slots');checks.push({eight:r.frames});
    await w('sampling').getByRole('button',{name:'8槽 · 50ms容差',exact:true}).click();
    r=(await read('sampling')).result.batch;assert(r.successes===7&&r.records[3].status==='too_far','tolerance');checks.push({tolerance:r.statuses});
    await w('sampling').getByRole('checkbox').check();r=(await read('sampling')).result.batch;assert(r.success_fraction===null&&r.query_count===0,'empty requests');checks.push({empty:r.success_fraction});await w('sampling').getByRole('checkbox').uncheck();
    await w('sampling').getByRole('combobox',{name:'选择政策',exact:true}).selectOption('hold_interval');
    await w('sampling').getByRole('combobox',{name:'时间资料',exact:true}).selectOption('gap');
    r=(await read('sampling')).result.single;assert(r.status==='uncovered','gap');checks.push({gap:r.status});
    await w('sampling').getByRole('combobox',{name:'时间资料',exact:true}).selectOption('unknown');
    await w('sampling').getByRole('button',{name:/^F6，/}).click();r=(await read('sampling')).result.single;assert(r.status==='unknown_duration','unknown duration');checks.push({unknown:r.status});
    await w('sampling').getByRole('slider',{name:/再单独查看/}).press('End');r=(await read('sampling')).result.single;assert(r.status==='out_of_segment','exclusive end');checks.push({end:r.status});
    await w('sampling').getByRole('button',{name:'原例4槽',exact:true}).click();
    await w('sampling').getByRole('combobox',{name:'最大时间误差',exact:true}).selectOption('40');
    await range(w('sampling').getByRole('slider',{name:/再单独查看/}),80);
    r=(await read('sampling')).result.single;assert(r.frame_id==='F1'&&r.abs_error==='1/25','tie and inclusive tolerance');checks.push({tie:r});
    await w('sampling').getByRole('combobox',{name:'选择政策',exact:true}).selectOption('causal_previous');r=(await read('sampling')).result.batch;assert(r.records.every(x=>x.future!==true),'causal timestamps');checks.push({causal:r.statuses});
    await w('sampling').getByRole('button',{name:'原例4槽',exact:true}).click();

    for(const [name,video,audio,difference] of [['共同减1秒','3/25','3/25','0'],['各自归零','3/25','17/100','1/20'],['共同减1.10秒','1/50','1/50','0']]){
      await w('alignment').getByRole('button',{name,exact:true}).click();const r=(await read('alignment')).result;
      assert(r.video===video&&r.audio===audio&&r.difference===difference,name);checks.push({clock:name,...r});
    }
    await range(w('alignment').getByRole('slider',{name:/音频原起点/}),1000);
    r=(await read('alignment')).result;assert(r.original_difference==='1/20'&&r.difference==='1/20','shared preserves offset');checks.push({clockOffset:r});
    await w('alignment').getByRole('button',{name:'共同减1秒',exact:true}).click();

    for(const [kind,count,language] of [['timesformer',96,null],['videomae',48,null],['qwen',48,12]]){
      await w('layout').getByRole('combobox',{name:'模型路线',exact:true}).selectOption(kind);r=(await read('layout')).result;
      assert(r.raw_tokens===count&&r.language_visual_tokens===language,'layout '+kind);checks.push({kind,raw:r.raw_tokens,language:r.language_visual_tokens});
    }
    await w('layout').getByRole('button',{name:'空间格23，第3行、第5列',exact:true}).click();
    assert((await w('layout').locator('.patch-grid .related').count())===4,'merge group');
    assert(await w('layout').locator('.scroll tbody tr').count()===8,'two time groups');checks.push({selectedPatch23:8});
    await w('layout').getByRole('combobox',{name:'模型路线',exact:true}).selectOption('videomae');
    await w('layout').getByRole('combobox',{name:'tube mask设定',exact:true}).selectOption('95');r=(await read('layout')).result;
    assert(r.masked_tokens===44&&r.visible_tokens===4,'floor mask');checks.push({mask95:r.masked_tokens,visible:r.visible_tokens});
    await w('layout').getByRole('combobox',{name:'tube mask设定',exact:true}).selectOption('100');r=(await read('layout')).result;assert(r.visible_tokens===0&&(await w('layout').textContent()).includes('退化条件'),'all masked');checks.push({mask100:r.visible_tokens});
    await w('layout').getByRole('combobox',{name:'模型路线',exact:true}).selectOption('qwen');
    await w('layout').getByRole('combobox',{name:'输入帧数',exact:true}).selectOption('16');r=(await read('layout')).result;assert(r.raw_tokens===192&&r.language_visual_tokens===48,'16frames');checks.push({qwen16:r.raw_tokens,language:r.language_visual_tokens});
    await w('layout').getByRole('combobox',{name:'输入帧数',exact:true}).selectOption('4');
    return {passed:true,checks,diagnostics:page.videoQA};
  }catch(error){return {passed:false,error:String(error),checks,diagnostics:page.videoQA}}
}
