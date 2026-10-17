async page => {
  const w=m=>page.locator('[data-video-mode="'+m+'"]'),read=async m=>JSON.parse(await w(m).locator('.raw-record pre').textContent());
  const checks=[],assert=(ok,message)=>{if(!ok)throw Error(message)};
  try {
    for(const mode of ['sampling','alignment','layout','budget','denominator','metrics','training']){
      const before=await w(mode).locator('.raw-record pre').textContent();
      await w(mode).getByRole('button',{name:'复制当前记录',exact:true}).click();
      await w(mode).getByRole('status').filter({hasText:'已复制当前记录'}).waitFor();
      const clipboard=await page.evaluate(()=>navigator.clipboard.readText());
      assert(clipboard.replace(/\r\n/g,'\n')===before,'clipboard complete '+mode);const parsed=JSON.parse(clipboard);assert(parsed.kind===mode&&parsed.sources.length===10,'record kind/provenance');
      checks.push({copy:mode,characters:clipboard.length,normalizedNewlinesOnly:true,sources:parsed.sources.length});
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
