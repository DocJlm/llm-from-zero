async page => {
  const checks=[],shots=[],assert=(v,m)=>{if(!v)throw Error(m)},w=mode=>page.locator('.rt-lab[data-replication-mode="'+mode+'"]')
  const capture=async(mode,name,target)=>{const element=target||w(mode);await element.evaluate(e=>scrollTo({top:scrollY+e.getBoundingClientRect().top-100,behavior:'instant'}));const path='output/playwright/replication1703-formal/'+name+'.png';await page.screenshot({path,animations:'disabled'});shots.push(path)}
  try{
    const sensitivity=w('sensitivity'),trace=w('trace')
    assert((await sensitivity.ariaSnapshot()).includes('采用哪组增量'),'sensitivity controls observed')
    await sensitivity.getByText('查看完整数值、条件和来源身份',{exact:true}).click()
    for(const zero of [true,false])for(const reference of ['declared','missing','double']){
      await sensitivity.getByRole('combobox',{name:'采用哪组增量',exact:true}).selectOption(zero?'zero':'nonzero')
      await sensitivity.getByRole('combobox',{name:'与哪种参考比较',exact:true}).selectOption(reference)
      const r=JSON.parse(await sensitivity.locator('.rt-record pre').innerText()).result
      assert(r.zero===zero&&r.reference===reference&&r.rows.length===6,'selected sensitivity record')
      assert(r.comparison.passed===(zero||reference==='declared'),'sensitivity result')
      assert(await sensitivity.locator('.rt-verdict strong').innerText()===(zero||reference==='declared'?'6 / 6':'2 / 6'),'visible coordinate count')
      if(zero&&reference!=='declared')assert((await sensitivity.locator('.rt-explanation').innerText()).includes('不能由这次“通过”证明'),'weak-check explanation')
      checks.push({zero,reference,passed:r.comparison.passed,coordinates:r.passed_coordinates,max_error:r.comparison.max_abs_error})
    }
    await sensitivity.getByText('查看完整数值、条件和来源身份',{exact:true}).click()
    await capture('sensitivity','sensitivity-desktop-nonzero')
    await trace.getByText('查看完整数值、条件和来源身份',{exact:true}).click()
    const labels=['初始前向','第一次 eval','第二次 eval','第一次 train','第二次 train']
    const operations=['initial_forward','eval_once','eval_twice','train_once','train_twice']
    for(const merge of [true,false]){
      await trace.getByRole('combobox',{name:'是否允许合并',exact:true}).selectOption(merge?'yes':'no')
      assert((await trace.locator('.rt-steps').ariaSnapshot()).includes('第一次 eval'),'trace buttons observed')
      const flags=[]
      for(let i=0;i<labels.length;i++){
        await trace.getByRole('button',{name:new RegExp('^'+labels[i])}).click()
        const r=JSON.parse(await trace.locator('.rt-record pre').innerText()).result
        assert(r.step===operations[i]&&r.current.merged===(merge&&(i===1||i===2)),'trace '+operations[i])
        assert(r.current.mode_method_return===(i===0?'not_called':'None'),'recorded return value')
        assert(await trace.locator('.rt-steps button[aria-pressed="true"]').count()===1,'one selected step')
        flags.push(r.current.merged)
      }
      checks.push({merge,flags})
    }
    await trace.getByRole('combobox',{name:'数值精度',exact:true}).selectOption('float32')
    await trace.getByRole('combobox',{name:'权重存储方向',exact:true}).selectOption('transposed')
    await trace.getByRole('combobox',{name:'是否允许合并',exact:true}).selectOption('yes')
    await trace.getByRole('button',{name:/^第一次 eval/}).click()
    const selected=JSON.parse(await trace.locator('.rt-record pre').innerText()).result
    assert(selected.dtype==='float32'&&selected.fan&&selected.current.stored_weight_shape.join(',')==='3,2','dtype and storage shape')
    const errorTexts=await trace.locator('.rt-errors dd').allTextContents()
    assert(errorTexts.every(x=>Number(x)>0),'small actual errors retained');checks.push({selectedFloat32Transposed:true,shape:selected.current.stored_weight_shape,visibleErrors:errorTexts})
    await trace.getByText('查看完整数值、条件和来源身份',{exact:true}).click()
    await capture('trace','trace-desktop-transposed');await capture('trace','trace-desktop-values',trace.locator('.rt-current'))
    await trace.getByRole('button',{name:'复位本例',exact:true}).click()
    assert(await trace.getByRole('combobox',{name:'数值精度',exact:true}).inputValue()==='float64','trace reset')
    assert(await sensitivity.getByRole('combobox',{name:'采用哪组增量',exact:true}).inputValue()==='nonzero','independent instance')
    await sensitivity.getByRole('button',{name:'复位本例',exact:true}).click();assert(await sensitivity.getByRole('combobox',{name:'与哪种参考比较',exact:true}).inputValue()==='missing','sensitivity reset')
    const button=trace.getByRole('button',{name:/^第二次 train/});await button.focus();await button.press('Enter')
    assert(await button.getAttribute('aria-pressed')==='true','keyboard step selection')
    const focus=await button.evaluate(e=>({visible:e.matches(':focus-visible'),width:parseFloat(getComputedStyle(e).outlineWidth)}));assert(focus.visible&&focus.width>=2,'focus outline');checks.push({independentReset:true,keyboardStep:focus})
    await trace.getByRole('button',{name:'复位本例',exact:true}).click()
    return {passed:Object.values(page.researchQA).every(a=>!a.length),checks,shots,diagnostics:page.researchQA}
  }catch(e){return {passed:false,error:String(e),checks,shots,diagnostics:page.researchQA}}
}
