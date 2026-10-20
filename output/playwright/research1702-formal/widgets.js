async page => {
  const checks=[],shots=[],assert=(v,m)=>{if(!v)throw Error(m)},w=mode=>page.locator('.re-lab[data-evidence-mode="'+mode+'"]')
  const capture=async(mode,name)=>{await w(mode).evaluate(e=>scrollTo({top:scrollY+e.getBoundingClientRect().top-100,behavior:'instant'}));const path='output/playwright/research1702-formal/'+name+'.png';await page.screenshot({path,animations:'disabled'});shots.push(path)}
  try{
    const rates=w('rates'),formula=w('formula')
    assert(await rates.locator('.re-result strong').innerText()==='32.62%','initial throughput')
    await rates.getByRole('combobox',{name:'这次计算哪个量',exact:true}).selectOption('time')
    assert(await rates.locator('.re-result strong').innerText()==='24.59%','time result')
    assert((await rates.locator('.re-condition').innerText()).includes('工作量固定'),'time assumption')
    await rates.getByText('查看输入、计算和来源身份',{exact:true}).click()
    const raw=JSON.parse(await rates.locator('.re-record pre').innerText())
    assert(raw.result.selected_fraction==='106/431'&&raw.result.model_execution===false,'exact time and provenance')
    await rates.getByText('查看输入、计算和来源身份',{exact:true}).click()
    checks.push({rate:'time',result:'106/431',percentage:'24.59%',assumptionVisible:true});await capture('rates','rates-desktop-time')
    await formula.getByText('查看输入、计算和来源身份',{exact:true}).click()
    for(const [p,relation,expected,printed] of [['1','same','1','1'],['1','orthogonal','0','0'],['2','same','1','1/2'],['2','orthogonal','0','-1/2']]){
      await formula.getByRole('combobox',{name:'每组方向数 p',exact:true}).selectOption(p)
      await formula.getByRole('combobox',{name:'两组方向的关系',exact:true}).selectOption(relation)
      const r=JSON.parse(await formula.locator('.re-record pre').innerText()).result
      assert(r.from_definition===expected&&r.derived_expression===expected&&r.printed_expression===printed,'formula '+p+relation)
      assert(JSON.stringify(await formula.locator('.re-comparison strong').allTextContents())===JSON.stringify([expected,expected,printed]),'visible formula results')
      assert((await formula.locator('.re-limit').innerText()).includes('没有证明作者实际分析代码'),'scope retained')
      checks.push({p,relation,definition:r.from_definition,printed:r.printed_expression,bases:r.bases})
    }
    await formula.getByText('查看输入、计算和来源身份',{exact:true}).click();await capture('formula','formula-desktop-orthogonal')
    await rates.getByRole('button',{name:'复位本例',exact:true}).click()
    assert(await rates.getByRole('combobox',{name:'这次计算哪个量',exact:true}).inputValue()==='throughput','rate reset')
    assert(await formula.getByRole('combobox',{name:'两组方向的关系',exact:true}).inputValue()==='orthogonal','other instance unchanged')
    await formula.getByRole('button',{name:'复位本例',exact:true}).click();assert(await formula.getByRole('combobox',{name:'每组方向数 p',exact:true}).inputValue()==='2','dimension reset')
    assert(await formula.getByRole('combobox',{name:'两组方向的关系',exact:true}).inputValue()==='same','relation reset');checks.push({independentReset:true})
    const select=rates.getByRole('combobox',{name:'这次计算哪个量',exact:true});await select.focus();await select.press('ArrowDown');await select.press('Enter')
    assert(await select.inputValue()==='time','keyboard change')
    const focus=await select.evaluate(e=>({visible:e.matches(':focus-visible'),style:getComputedStyle(e).outlineStyle,width:parseFloat(getComputedStyle(e).outlineWidth)}))
    assert(focus.visible&&focus.style!=='none'&&focus.width>=2,'visible focus');checks.push({keyboard:focus});await rates.getByRole('button',{name:'复位本例',exact:true}).click()
    return {passed:Object.values(page.researchQA).every(a=>!a.length),checks,shots,diagnostics:page.researchQA}
  }catch(e){return {passed:false,error:String(e),checks,shots,diagnostics:page.researchQA}}
}
