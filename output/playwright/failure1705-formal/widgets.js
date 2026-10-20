async page => {
  const checks=[],shots=[],assert=(v,m)=>{if(!v)throw Error(m)},w=m=>page.locator('[data-failure-mode="'+m+'"]')
  const capture=async(name,target)=>{await target.evaluate(e=>scrollTo({top:scrollY+e.getBoundingClientRect().top-110,behavior:'instant'}));const path='output/playwright/failure1705-formal/'+name+'.png';await page.screenshot({path,animations:'disabled'});shots.push(path)}
  try{
    const archive=w('archive'),intervals=w('intervals')
    for(const [id,count,observation] of [['saved_check_path',1,'ValueError'],['fixture_identity_blind',4,'静态回归'],['zero_increment_control',1,'非零B']]){
      await archive.getByRole('combobox',{name:'选择历史案例',exact:true}).selectOption(id)
      assert((await archive.locator('.fe-evidence article').first().innerText()).includes(observation),'observed '+id)
      assert(await archive.locator('.fe-evidence article').count()===4,'four separated evidence fields')
      await archive.locator('.fe-identities summary').click()
      assert(await archive.locator('.fe-identities li').count()===count,'source identities '+id)
      await archive.locator('.fe-record summary').click()
      const record=JSON.parse(await archive.locator('.fe-record pre').innerText())
      assert(record.result.id===id&&record.result.evidence.length===count&&record.result.not_proved.length===3,'full archive record')
      assert(record.sources.length===4,'data source bindings')
      await archive.locator('.fe-record summary').click();await archive.locator('.fe-identities summary').click()
      checks.push({id,count,origin:record.result.origin,observation:record.result.observed})
      if(id==='zero_increment_control'){
        assert(await archive.locator('tbody tr').count()===4,'four original rows')
        assert((await archive.locator('tbody').innerText()).includes('2.220446049250313e-16'),'full small error')
        await capture('desktop-archive-control',archive.locator('.fe-scroll'))
      }else await capture('desktop-archive-'+id,archive)
    }
    const cases=[
      ['wide_near_zero',0,.2,false,false,-.39199279690801075,.39199279690801075,-.3289707253902943,.3289707253902943],
      ['precise_near_zero',0,.05,false,true,-.09799819922700269,.09799819922700269,-.08224268134757358,.08224268134757358],
      ['small_positive_precise',.1,.03,true,true,.0412010804637984,.15879891953620162,.050654391191455865,.14934560880854414],
      ['large_positive_precise',.4,.05,true,false,.3020018007729973,.4979981992270027,.31775731865242646,.4822426813475736],
      ['negative_precise',-.4,.05,true,false,-.4979981992270027,-.3020018007729973,-.4822426813475736,-.31775731865242646]
    ]
    for(const [id,estimate,se,zero,equiv,z0,z1,e0,e1] of cases){
      await intervals.getByRole('combobox',{name:'选择假设情形',exact:true}).selectOption(id)
      await intervals.locator('.fe-record summary').click()
      const record=JSON.parse(await intervals.locator('.fe-record pre').innerText()),r=record.result
      assert(r.id===id&&r.estimate===estimate&&r.known_se===se,'input scenario')
      assert(r.zero_test.reject===zero&&r.equivalence_test.reject_union_null===equiv,'two decisions')
      assert(JSON.stringify(r.zero_test.interval)===JSON.stringify([z0,z1])&&JSON.stringify(r.equivalence_test.interval)===JSON.stringify([e0,e1]),'full endpoints')
      assert(record.provenance==='author_assumptions_not_observed_model_data'&&r.near_numeric_boundary===false,'source scope')
      const chart=await intervals.locator('svg').evaluate(e=>({intervals:[...e.querySelectorAll('.fe-interval')].map(l=>[Number(l.getAttribute('x1')),Number(l.getAttribute('x2'))]),points:[...e.querySelectorAll('circle')].map(c=>Number(c.getAttribute('cx'))),labels:e.getAttribute('aria-labelledby').split(' ').map(id=>document.getElementById(id)?.textContent)}))
      const x=v=>70+(v+.6)/1.2*480,close=(a,b)=>Math.abs(a-b)<1e-9
      assert(chart.intervals.flat().every((v,i)=>close(v,[z0,z1,e0,e1].map(x)[i]))&&chart.points.every(v=>close(v,x(estimate))),'SVG matches retained endpoints on fixed scale')
      assert(chart.labels.every(Boolean),'chart accessible labels')
      const labels=await intervals.locator('.fe-decisions strong').allTextContents()
      assert(labels[0]===(zero?'拒绝零差异':'未拒绝零差异')&&labels[1]===(equiv?'支持所设范围内等效':'尚不支持等效'),'visible labels')
      checks.push({id,estimate,se,zero,equiv,chart,labels})
      await intervals.locator('.fe-record summary').click()
      if(['wide_near_zero','small_positive_precise','negative_precise'].includes(id))await capture('desktop-intervals-'+id,intervals)
    }
    await archive.getByRole('button',{name:'复位本例',exact:true}).press('Enter')
    assert(await archive.getByRole('combobox').inputValue()==='saved_check_path','archive reset')
    assert(await intervals.getByRole('combobox').inputValue()==='negative_precise','other instance unchanged')
    await intervals.getByRole('button',{name:'复位本例',exact:true}).press('Enter')
    assert(await intervals.getByRole('combobox').inputValue()==='wide_near_zero','interval reset')
    const selector=intervals.getByRole('combobox')
    await selector.focus();await selector.press('ArrowDown');await selector.press('Enter')
    assert(await selector.inputValue()==='precise_near_zero','keyboard selection')
    assert(await selector.evaluate(e=>e.matches(':focus-visible')),'keyboard visible focus')
    await intervals.getByRole('button',{name:'复位本例',exact:true}).click()
    checks.push({independentReset:true,keyboardSelect:true,keyboardReset:true})
    return {passed:true,checks,shots,diagnostics:page.researchQA,scope:'interaction assertions; final diagnostics checked separately with loaded fonts'}
  }catch(e){return {passed:false,error:String(e),checks,shots,diagnostics:page.researchQA}}
}
