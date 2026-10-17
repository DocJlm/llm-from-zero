async page => {
  const checks=[],w=m=>page.locator('[data-latent-mode="'+m+'"]');
  const assert=(ok,m)=>{if(!ok)throw Error(m)},close=(a,b)=>Math.abs(a-b)<1e-9;
  const read=async m=>JSON.parse(await w(m).locator('.raw-record pre').textContent());
  try{
    await w('size').getByRole('button',{name:'空间小，字节反而多',exact:true}).click();let r=(await read('size')).result;
    assert(r.position_ratio===4&&r.byte_ratio===.1875,'size hydration');checks.push('size preset');
    await w('collision').getByRole('slider',{name:/A出现的概率/}).press('Home');await w('collision').getByRole('button',{name:'用条件均值解码',exact:true}).click();r=(await read('collision')).result;
    assert(r.minimum_risk===0&&r.deterministic_risk===0&&r.prediction[0]===-1,'collision hydration');checks.push('collision keyboard and mean');
    await w('scale').getByRole('slider',{name:/潜尺度/}).press('End');r=(await read('scale')).result;assert(close(r.recovered_u,2)&&close(r.recovered_z,8),'scale hydration');checks.push('scale inverse');
    await w('attention').getByRole('combobox',{name:'可读条件',exact:true}).selectOption('first-two');await w('attention').getByRole('checkbox').check();r=(await read('attention')).result;
    assert(r.order.join()==='2,0,1'&&close(r.output[0][0],2/3)&&close(r.output[0][1],1/3),'mask permutation hydration');checks.push('attention mask and permutation');
    await w('attention').getByRole('combobox',{name:'可读条件',exact:true}).selectOption('none');r=(await read('attention')).result;assert(!r.valid&&r.output===null,'empty mask');checks.push('explicit empty condition');
    await w('guidance').getByRole('button',{name:'s=1',exact:true}).click();r=(await read('guidance')).result;assert(close(r.mixed[0],.2)&&r.scale_w===0,'guidance hydration');checks.push('CFG endpoint');
    await w('cost').getByRole('combobox',{name:'推理每批图片数',exact:true}).selectOption('10');r=(await read('cost')).result;assert(r.last_batch_images===4&&r.batch_network_calls===60&&r.branch_sample_evaluations===960,'cost tail');checks.push('cost counts');
    await w('cost').getByRole('combobox',{name:'每进程微批m',exact:true}).selectOption('8');assert(!(await read('cost')).result.valid_accumulation,'cost invalid accumulation');checks.push('invalid accumulation');
    for(const mode of ['size','collision','scale','attention','guidance','cost']){
      const expected=await read(mode);await w(mode).getByRole('button',{name:'复制计算记录',exact:true}).click();
      const copied=await page.evaluate(()=>navigator.clipboard.readText());assert(JSON.stringify(JSON.parse(copied))===JSON.stringify(expected),'copy '+mode);
      await w(mode).getByRole('button',{name:'恢复本例',exact:true}).click();
    }
    assert((await read('size')).result.byte_ratio===12&&close((await read('guidance')).result.mixed[0],-1.6),'reset baseline');checks.push('six complete JSON copies and resets');
    assert(Object.values(page.formalLatentQA).every(a=>a.length===0),'diagnostics');return {passed:true,checks,diagnostics:page.formalLatentQA};
  }catch(error){return {passed:false,error:String(error),checks,diagnostics:page.formalLatentQA};}
}
