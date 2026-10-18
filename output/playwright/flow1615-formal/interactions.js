async page => {
  const checks=[],snapshots={},assert=(v,m)=>{if(!v)throw Error(m)};
  const modes=['path','average','convert','coupling','solver','denominator'],w=m=>page.locator('[data-flow-mode="'+m+'"]');
  const read=async m=>JSON.parse(await w(m).locator('.raw-record pre').textContent());
  const reset=async m=>w(m).getByRole('button',{name:'复位本例',exact:true}).click();
  try{
    for(const mode of modes){snapshots[mode]=await w(mode).ariaSnapshot();assert(snapshots[mode].includes('复位本例'),'fresh widget controls '+mode)}
    await w('path').getByRole('combobox',{name:'时钟关系',exact:true}).selectOption('reverse');await w('path').getByRole('slider',{name:/读者时钟/}).press('Home');
    let r=(await read('path')).result;assert(r.t===1&&JSON.stringify(r.current)==='[0,3,2,-1]'&&r.dt_ds===-1,'reverse clock integrated');checks.push({mode:'path',reverseAtDataEndpoint:true});await reset('path');
    await w('average').getByRole('slider',{name:/标签\+2的概率/}).press('End');await w('average').getByRole('button',{name:'把预测改为条件平均',exact:true}).click();
    r=(await read('average')).result;assert(r.conditional_mean===2&&r.expected_loss===0,'degenerate posterior');checks.push({mode:'average',posteriorEndpoint:true});await reset('average');
    await w('convert').getByRole('combobox',{name:'原生预测对象',exact:true}).selectOption('data');await w('convert').getByRole('slider',{name:/时间 t/}).press('End');
    r=(await read('convert')).result;assert(!r.valid&&r.converted_velocity===null&&(await w('convert').textContent()).includes('sigma=0'),'singular endpoint visible');checks.push({mode:'convert',nullBoundaryVisible:true});await reset('convert');
    await w('coupling').getByRole('combobox',{name:'端点怎样配对',exact:true}).selectOption('teacher');await w('coupling').getByRole('slider',{name:/给定教师偏差/}).press('Home');
    r=(await read('coupling')).result;assert(r.total_squared_cost===25&&r.endpoint_mean_error===.5&&r.conditional_acceleration===0,'biased teacher retained');checks.push({mode:'coupling',straightBiasedTeacher:true});await reset('coupling');
    await w('solver').getByRole('combobox',{name:'每种方法的NFE',exact:true}).selectOption('128');await w('solver').getByRole('combobox',{name:'图中观察的方法',exact:true}).selectOption('midpoint');await w('solver').getByRole('slider',{name:/第一坐标速度偏差/}).press('End');
    r=await read('solver');assert(r.result.total_field_calls===384&&r.inputs.bias===.5&&r.result.rows.every(x=>x.field_error>.62),'integrated solver budget');assert((await w('solver').getByRole('img').getAttribute('aria-label')).includes('midpoint'),'selected plot');checks.push({mode:'solver',equalNFEAndBias:true,selectedPlot:true});await reset('solver');
    await w('denominator').getByRole('combobox',{name:'rank数 W',exact:true}).selectOption('8');await w('denominator').getByRole('slider',{name:/全局有效样本/}).press('Home');await w('denominator').getByRole('slider',{name:/返回有效输出/}).press('Home');
    r=(await read('denominator')).result;assert(r.global_gradient===4&&r.averaged_rank_gradient===4&&r.ranks.filter(x=>!x.count).length===7&&r.returned_success_rate===null&&r.success===0,'empty ranks and zero return');checks.push({mode:'denominator',emptyRanks:true,failedDenominator:true});await reset('denominator');
    for(const mode of modes){
      const panel=w(mode).locator('.raw-record'),summary=panel.locator('summary');
      if(await panel.evaluate(e=>e.open))await summary.click();await summary.focus();await summary.press('Enter');assert(await panel.evaluate(e=>e.open),'keyboard details '+mode);
      const expected=await panel.locator('pre').textContent();await w(mode).getByRole('button',{name:'复制当前记录',exact:true}).click();
      await w(mode).locator('.copy-status').filter({hasText:'已复制当前记录'}).waitFor();
      const actual=await page.evaluate(()=>navigator.clipboard.readText());assert(actual.replace(/\r\n/g,'\n')===expected.replace(/\r\n/g,'\n'),'full clipboard text '+mode);
      assert(JSON.stringify(JSON.parse(actual))===JSON.stringify(JSON.parse(expected)),'full clipboard JSON '+mode);
      const record=JSON.parse(actual);assert(record.mode===mode&&record.model_runs===0&&record.sources.length===5,'record scope '+mode);
      await summary.focus();await summary.press('Enter');checks.push({mode,keyboardDetails:true,completeClipboard:true});
    }
    assert(Object.values(page.formalFlowQA).every(a=>a.length===0),'diagnostics');
    return {passed:true,checks,snapshots,diagnostics:page.formalFlowQA,scope:'integration actions on the formal page; does not rerun old numeric or full fixture matrix'};
  }catch(error){return {passed:false,error:String(error),checks,snapshots,diagnostics:page.formalFlowQA}}
}
