async page => {
  const checks=[],shots=[],assert=(v,m)=>{if(!v)throw Error(m)},w=mode=>page.locator('[data-comparison-mode="'+mode+'"]')
  const capture=async(name,target)=>{await target.evaluate(e=>scrollTo({top:scrollY+e.getBoundingClientRect().top-100,behavior:'instant'}));const path='output/playwright/comparisons1704-formal/'+name+'.png';await page.screenshot({path,animations:'disabled'});shots.push(path)}
  try{
    const f=w('factorial'),r=w('rng')
    assert((await f.ariaSnapshot()).includes('题表怎样加权'),'factorial controls observed')
    assert((await r.ariaSnapshot()).includes('随机状态怎样组织'),'random controls observed')
    await f.getByText('查看完整结果与来源身份',{exact:true}).click()
    for(const weighting of ['question','parent'])for(const factor of ['a','b']){
      await f.getByRole('combobox',{name:'题表怎样加权',exact:true}).selectOption(weighting)
      await f.getByRole('combobox',{name:'观察哪项改动',exact:true}).selectOption(factor)
      const result=JSON.parse(await f.locator('.cc-record pre').innerText()).result
      const expected=weighting==='question'?['1/2','5/8','5/8','7/8']:['1/2','3/4','7/12','11/12']
      assert(result.weighting===weighting&&result.factor===factor,'selection identity')
      assert(JSON.stringify(await f.locator('.cc-cell>strong').allTextContents())===JSON.stringify(expected),'four saved means')
      const conditional=weighting==='question'?['1/8','1/4']:factor==='a'?['1/4','1/3']:['1/12','1/6']
      assert(JSON.stringify(await f.locator('.cc-conditional strong').allTextContents())===JSON.stringify(conditional),'conditional effects')
      assert(await f.locator('.cc-main dd').innerText()===(weighting==='question'?'1/8':'1/12'),'visible exact interaction')
      const q6=result.rows.find(x=>x.id==='Q6');assert(q6.interaction===1&&q6.weight===(weighting==='question'?'1/8':'1/12'),'Q6 explanation identity')
      checks.push({weighting,factor,means:expected,conditional,interaction:result.interaction,q6})
    }
    await f.getByText('查看完整结果与来源身份',{exact:true}).click()
    await capture('factorial-desktop-parent',f)
    await r.getByText('查看完整结果与来源身份',{exact:true}).click()
    for(const organization of ['shared','separate'])for(const draws of ['2','3']){
      await r.getByRole('combobox',{name:'随机状态怎样组织',exact:true}).selectOption(organization)
      await r.getByRole('combobox',{name:'前段取数次数',exact:true}).selectOption(draws)
      const result=JSON.parse(await r.locator('.cc-record pre').innerText()).result
      assert(result.organization===organization&&result.draws===Number(draws),'record choice')
      assert(result.same===(draws==='2'||organization==='separate'),'state comparison')
      assert(await r.locator('.cc-verdict strong').innerText()===(result.same?'后段三数相同':'后段三数改变'),'visible result')
      const values=await r.locator('.cc-after code').allTextContents()
      assert(values.every((v,i)=>Number(v)===result.current.augmentation_draws[i]),'full saved decimal values')
      assert(result.independence_claim===false,'not independence proof')
      checks.push({organization,draws:Number(draws),same:result.same,after:values})
    }
    await r.getByText('查看完整结果与来源身份',{exact:true}).click()
    await capture('rng-desktop-separate',r)
    await r.getByRole('combobox',{name:'随机状态怎样组织',exact:true}).selectOption('shared')
    await capture('rng-desktop-shared',r)
    await r.getByText('对照：前段取2次时的后段三数',{exact:true}).click()
    assert((await r.locator('.cc-reference code').allTextContents())[0]==='0.420571580830845','reference full number')
    await capture('rng-desktop-values',r.locator('.cc-stream').first())
    await r.getByText('对照：前段取2次时的后段三数',{exact:true}).click()
    const reset=r.getByRole('button',{name:'复位本例',exact:true})
    await reset.focus();await reset.press('Enter')
    assert(await r.getByRole('combobox',{name:'前段取数次数',exact:true}).inputValue()==='3','random reset')
    assert(await f.getByRole('combobox',{name:'题表怎样加权',exact:true}).inputValue()==='parent','independent instances')
    const focus=await reset.evaluate(e=>({visible:e.matches(':focus-visible'),width:parseFloat(getComputedStyle(e).outlineWidth)}));assert(focus.visible&&focus.width>=2,'visible keyboard focus')
    await f.getByRole('button',{name:'复位本例',exact:true}).click()
    assert(await f.getByRole('combobox',{name:'题表怎样加权',exact:true}).inputValue()==='question','factorial reset')
    checks.push({independentReset:true,keyboard:focus})
    return {passed:Object.values(page.researchQA).every(a=>!a.length),checks,shots,diagnostics:page.researchQA}
  }catch(e){return {passed:false,error:String(e),checks,shots,diagnostics:page.researchQA}}
}
