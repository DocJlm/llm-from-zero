async page => {
  const w=m=>page.locator('[data-video-mode="'+m+'"]'),read=async m=>JSON.parse(await w(m).locator('.raw-record pre').textContent());
  const checks=[],assert=(ok,message)=>{if(!ok)throw Error(message)};
  try {
    for(const [name,n,mean,weight] of [['练习6原例',10,'7/5','-7/50'],['每微批同样多',8,'5/4','-1/8'],['全空窗口',0,null,null]]){
      await w('training').getByRole('button',{name,exact:true}).click();const r=(await read('training')).result;
      assert(r.valid_count===n&&r.global_mean===mean&&r.weight_after===weight,name);checks.push({training:name,result:r});
    }
    await w('training').getByRole('button',{name:'练习6原例',exact:true}).click();
    for(const m of [0,1])await w('training').getByRole('combobox',{name:'rank0微批'+m+'的有效目标数',exact:true}).selectOption('0');
    let r=(await read('training')).result;assert(r.valid_count===6&&r.global_mean==='1'&&r.ranks[0].local_mean===null,'empty rank');checks.push({emptyRank:r});
    await w('training').getByRole('button',{name:'练习6原例',exact:true}).click();
    for(const mode of ['sampling','alignment','layout','budget','denominator','metrics','training']){
      const before=await w(mode).locator('.raw-record pre').textContent();
      await w(mode).getByRole('button',{name:'复制当前记录',exact:true}).click();
      await w(mode).getByRole('status').filter({hasText:'已复制当前记录'}).waitFor();
      const clipboard=await page.evaluate(()=>navigator.clipboard.readText());
      assert(clipboard===before,'clipboard complete '+mode);const parsed=JSON.parse(clipboard);assert(parsed.kind===mode&&parsed.sources.length===10,'record kind/provenance');
      checks.push({copy:mode,characters:clipboard.length,sources:parsed.sources.length});
      await w(mode).locator('summary').click();assert(await w(mode).locator('pre').isVisible(),'record expanded');
      await w(mode).locator('summary').click();
    }
    await w('training').getByRole('button',{name:'全空窗口',exact:true}).click();
    assert((await w('training').getByRole('status').textContent())==='','copy status invalidated');checks.push({copyStatusReset:true});
    await w('training').getByRole('button',{name:'练习6原例',exact:true}).click();
    const summaries=page.locator('.vp-doc details').filter({has:page.locator('summary',{hasText:'展开完整解答'})});
    assert(await summaries.count()===6,'six exercise details');
    for(let i=0;i<6;i++){const s=summaries.nth(i);await s.locator('summary').click();assert(await s.getAttribute('open')!==null,'answer open '+i);assert((await s.textContent()).length>100,'answer content');}
    checks.push({exerciseAnswersOpened:6});
    for(let i=0;i<6;i++)await summaries.nth(i).locator('summary').click();
    return {passed:true,checks,diagnostics:page.videoQA};
  }catch(error){return {passed:false,error:String(error),checks,diagnostics:page.videoQA}}
}
