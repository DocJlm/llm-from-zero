async page => {
  const checks=[],shots=[],assert=(v,m)=>{if(!v)throw Error(m)},w=m=>page.locator('[data-record-mode="'+m+'"]')
  const capture=async(name,target)=>{await target.evaluate(e=>scrollTo({top:scrollY+e.getBoundingClientRect().top-110,behavior:'instant'}));const path='output/playwright/records1706-formal/'+name+'.png';await page.screenshot({path,animations:'disabled'});shots.push(path)}
  try{
    const integrity=w('integrity'),resources=w('resources')
    const anchor='ac85edb539ea796c1bcc3bc83635a6019a7ed46cd6397a1d6f86507be0c22cb9'
    for(const [id,values] of [['unchanged',[true,true]],['changed_file',[false,false]],['changed_file_and_manifest',[true,false]]]){
      await integrity.getByRole('combobox',{name:'包的状态',exact:true}).selectOption(id)
      for(const [i,basis] of ['internal_only','prior_anchor'].entries()){
        await integrity.getByRole('combobox',{name:'依据哪份清单身份',exact:true}).selectOption(basis)
        await integrity.locator('.rr-record summary').click()
        const record=JSON.parse(await integrity.locator('.rr-record pre').innerText()),r=record.result
        assert(r.packet.id===id&&r.outcome.mode===basis&&r.outcome.accepted===values[i],'retained verdict')
        assert(r.anchor===anchor&&record.sources.length===5,'retained anchor and source identities')
        const verdict=await integrity.locator('.rr-verdict strong').innerText()
        assert(verdict===(values[i]?'文件检查通过':'文件检查拒绝'),'visible verdict')
        const hashes=await integrity.locator(':scope > .rr-identities code').allTextContents()
        assert(hashes[0]===r.packet.manifest_sha256&&hashes[1]===anchor,'visible full manifest hashes')
        if(!values[i])assert((await integrity.locator('.rr-verdict code').innerText())===r.outcome.error,'saved refusal text')
        await integrity.locator('.rr-record summary').click()
        checks.push({id,basis,accepted:values[i],hashes,error:r.outcome.error??null})
        if((id==='unchanged'&&i===0)||(id==='changed_file'&&i===1)||id==='changed_file_and_manifest')await capture('desktop-integrity-'+id+'-'+basis,integrity)
      }
      await integrity.locator('.rr-file summary').click()
      const file=await integrity.locator('.rr-file code').allTextContents()
      assert(file.length===2&&(file[0]===file[1])===(id!=='changed_file'),'actual and listed inspection digest')
      await integrity.locator('.rr-file summary').click()
    }
    for(const [id,cost,union,sum,gap,stop,complete] of [
      ['unknown_end',480,240,350,20,150,false],['authored_confirmed_end_170',520,250,370,10,170,true]]){
      await resources.getByRole('combobox',{name:'C的结束证据',exact:true}).selectOption(id)
      await resources.locator('.rr-record summary').click()
      const record=JSON.parse(await resources.locator('.rr-record pre').innerText()),r=record.result,s=r.summary
      assert(r.id===id&&s.per_device_class['GPU-A'].known_device_seconds===cost&&s.total_complete===complete,'resource amount and completeness')
      assert(s.observed_union.seconds===union&&s.observed_envelope_seconds===260&&s.sum_segment_observed_seconds===sum&&s.uncovered_within_observed_envelope_seconds===gap,'four time measures')
      assert(s.money===null&&s.energy===null&&s.model_executed===false&&r.planned.length===1,'resource scope')
      const c=r.rows.find(x=>x.attempt==='C');assert(c.stop===stop&&c.lowerBound===!complete,'last observed is not invented end')
      const chart=await resources.locator('svg').evaluate(e=>({bars:[...e.querySelectorAll('.rr-bar')].map(x=>[Number(x.getAttribute('x1')),Number(x.getAttribute('x2'))]),open:e.querySelectorAll('.rr-open').length,labels:e.getAttribute('aria-labelledby').split(' ').map(id=>document.getElementById(id)?.textContent)}))
      const x=v=>118+(v+20)/260*494,ends=[[-20,0],[0,120],[30,90],[120,stop],[100,160],[180,240]]
      assert(chart.bars.length===6&&chart.bars.flat().every((v,i)=>Math.abs(v-ends.flat().map(x)[i])<1e-9),'fixed timeline coordinates')
      assert(chart.open===(complete?0:1)&&chart.labels.every(Boolean),'unknown marker and accessible labels')
      assert(await resources.locator('tbody tr').count()===6,'six observed rows')
      const values=await resources.locator('.rr-devices dd').allTextContents()
      assert(JSON.stringify(values)===JSON.stringify(['80',(complete?'':'至少 ')+cost,'60']),'separate visible class totals')
      await resources.locator('.rr-record summary').click()
      checks.push({id,cost,union,sum,gap,stop,complete,chart,values})
      await capture('desktop-resources-'+id,resources)
      if(complete)await capture('desktop-resource-values',resources.locator('.rr-devices'))
    }
    await integrity.getByRole('button',{name:'复位本例',exact:true}).press('Enter')
    assert(await integrity.getByRole('combobox',{name:'包的状态',exact:true}).inputValue()==='unchanged','integrity reset')
    assert(await resources.getByRole('combobox').inputValue()==='authored_confirmed_end_170','resource instance unaffected')
    await resources.getByRole('button',{name:'复位本例',exact:true}).press('Enter')
    assert(await resources.getByRole('combobox').inputValue()==='unknown_end','resource reset')
    const selector=integrity.getByRole('combobox',{name:'包的状态',exact:true})
    await selector.focus();await selector.press('End');await selector.press('Enter')
    assert(await selector.inputValue()==='changed_file_and_manifest'&&await selector.evaluate(e=>e.matches(':focus-visible')),'keyboard selection and focus')
    await integrity.getByRole('button',{name:'复位本例',exact:true}).click()
    checks.push({independentReset:true,keyboardSelect:true,keyboardReset:true})
    return {passed:true,checks,shots,diagnostics:page.researchQA,scope:'interaction assertions; final diagnostics checked separately'}
  }catch(e){return {passed:false,error:String(e),checks,shots,diagnostics:page.researchQA}}
}
