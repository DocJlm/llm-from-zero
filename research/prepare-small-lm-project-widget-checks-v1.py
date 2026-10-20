from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'output/playwright/smalllm1707-formal'
data=json.loads((ROOT/'docs/.vitepress/theme/data/small-lm-project-examples.json').read_bytes())
warning=json.loads((OUT/'diagnostic-policy.json').read_bytes())['exact_warning']
diagnostic="page.smallLmQA.errors.length===0&&page.smallLmQA.failedRequests.length===0&&page.smallLmQA.badResponses.length===0&&page.smallLmQA.console.every(m=>m.type==='warning'&&m.text==="+json.dumps(warning)+")"
def save(name,text):
    with (OUT/name).open('x',encoding='utf-8') as f:f.write(text.replace('DIAGNOSTIC_CHECK',diagnostic))
materials=r'''async page => {
  const expected=MATERIAL_DATA,checks=[],shots=[],assert=(v,m)=>{if(!v)throw Error(m)}
  const widget=page.locator('.slm-lab[data-small-lm-mode="materials"]'),generation=page.locator('.slm-lab[data-small-lm-mode="generation"]')
  try{
    await page.setViewportSize({width:1440,height:1000})
    assert((await widget.ariaSnapshot()).includes('选择材料'),'material controls observed')
    for(const item of expected){
      await widget.getByRole('combobox',{name:'选择材料',exact:true}).selectOption(item.id)
      const observed=await widget.evaluate(e=>({
        decision:e.querySelector('.slm-decision strong').textContent,
        equality:e.querySelector('.slm-equality strong').textContent,
        ledger:[...e.querySelectorAll('.slm-ledger dd')].map(n=>Number(n.textContent.replaceAll(',',''))),
        rows:[...e.querySelectorAll('tbody tr')].map(tr=>[...tr.querySelectorAll('td')].map(n=>Number(n.textContent.replaceAll(',','')))),
        roles:[...e.querySelectorAll('tbody th')].map(n=>n.textContent)
      }))
      assert(observed.decision===item.decision,'saved decision')
      assert(observed.equality===(item.arms_identical?'相同':'不同'),'stream equality')
      assert(JSON.stringify(observed.ledger)===JSON.stringify([item.raw_records,item.copies_removed,item.cross_split_quarantined_ids.length]),'material ledger')
      const rows=['train-retain','train-dedup','validation','test'].map(r=>['documents','normalized_bytes','stream_tokens','document_eos_targets'].map(k=>item.statistics[r][k]))
      assert(JSON.stringify(observed.rows)===JSON.stringify(rows),'all four material rows')
      assert(observed.roles[3]===item.test_role,'test role boundary')
      await widget.getByText('查看材料的清单身份与精确组',{exact:true}).click()
      assert((await widget.locator('.slm-digest').textContent()).trim()===item.prepared_manifest_sha256,'complete manifest identity')
      const path='output/playwright/smalllm1707-formal/material-'+item.id+'.png'
      await widget.screenshot({path,animations:'disabled'});shots.push(path)
      await widget.getByText('查看材料的清单身份与精确组',{exact:true}).click()
      await widget.getByText('查看当前记录与来源身份',{exact:true}).click()
      const raw=JSON.parse(await widget.locator('.slm-record pre').textContent())
      assert(raw.record.prepared_manifest_sha256===item.prepared_manifest_sha256&&raw.sources.length===26,'full source record')
      await widget.getByText('查看当前记录与来源身份',{exact:true}).click()
      checks.push({material:item.id,...observed,sourceIdentity:true})
    }
    await generation.getByRole('combobox',{name:'固定提示',exact:true}).selectOption('long-note')
    const slider=generation.getByRole('slider',{name:'选择保存的采样步骤',exact:true})
    await slider.focus();await slider.press('ArrowRight')
    await widget.getByRole('button',{name:'复位本例',exact:true}).click()
    assert(await generation.getByRole('combobox',{name:'固定提示',exact:true}).inputValue()==='long-note','independent prompt')
    assert(await slider.inputValue()==='2','independent step')
    assert(await widget.getByRole('combobox',{name:'选择材料',exact:true}).inputValue()==='author','material reset')
    await generation.getByRole('button',{name:'复位本例',exact:true}).click()
    checks.push({independentResets:true})
    return {passed:DIAGNOSTIC_CHECK,checks,shots,diagnostics:page.smallLmQA}
  }catch(e){return {passed:false,error:String(e),checks,shots,diagnostics:page.smallLmQA}}
}'''
save('materials.js',materials.replace('MATERIAL_DATA',json.dumps(data['materials'],ensure_ascii=False)))
template=r'''async page => {
  const expected=GENERATION_DATA,checks=[],shots=[],assert=(v,m)=>{if(!v)throw Error(m)}
  const widget=page.locator('.slm-lab[data-small-lm-mode="generation"]')
  const label=id=>id===256?'BOS':id===257?'EOS':id===258?'PAD':String(id)
  try{
    await page.setViewportSize({width:1440,height:1000})
    assert((await widget.ariaSnapshot()).includes('选择保存的采样步骤'),'generation controls observed')
    await widget.getByRole('combobox',{name:'训练条件',exact:true}).selectOption(CONDITION_VALUE)
    for(const sample of expected){
      await widget.getByRole('combobox',{name:'固定提示',exact:true}).selectOption(sample.id)
      const slider=widget.getByRole('slider',{name:'选择保存的采样步骤',exact:true})
      assert(await slider.inputValue()==='1','prompt change resets to first step')
      assert((await widget.locator('.slm-prompt p').textContent())===(sample.normalized_prompt||'（空提示）'),'full prompt')
      const observedSteps=[]
      for(let i=0;i<sample.trace.length;i++){
        const t=sample.trace[i]
        await slider.focus()
        if(i===0)await slider.press('Home');else await slider.press('ArrowRight')
        const actual=await widget.evaluate(e=>({
          step:Number(e.querySelector('input[type=range]').value),
          tokens:[...e.querySelectorAll('.slm-window strong')].map(x=>x.textContent),
          status:e.querySelector('.slm-step-status').textContent,
          selected:e.querySelector('.slm-selected strong').textContent,
          probabilities:[...e.querySelectorAll('.slm-probabilities dd')].map(x=>x.textContent),
          output:[...e.querySelectorAll('.slm-bytes code')].map(x=>x.textContent).join(''),
          errorPositions:[...e.querySelectorAll('.slm-bytes .slm-byte-error small')].map(x=>Number(x.textContent))
        }))
        assert(actual.step===i+1,'native keyboard step')
        assert(JSON.stringify(actual.tokens)===JSON.stringify(t.input_ids.map(label)),'actual input window '+sample.id+' '+(i+1))
        assert(actual.status.includes('裁去'+t.dropped_history_tokens+'个编号'),'cropped token count')
        assert(actual.selected.startsWith('ID '+t.sampled_id+' '),'selected token')
        assert(JSON.stringify(actual.probabilities)===JSON.stringify([t.unrestricted_model_probability.toFixed(8),t.sampling_probability.toFixed(8)]),'separate probabilities')
        assert(actual.output===sample.raw_hex,'full output does not change with selected step')
        assert(JSON.stringify(actual.errorPositions)===JSON.stringify(Array.from({length:sample.utf8.decode_error.end-sample.utf8.decode_error.start},(_,k)=>sample.utf8.decode_error.start+k)),'first error range')
        observedSteps.push({step:actual.step,inputCount:actual.tokens.length,dropped:t.dropped_history_tokens,sampled:t.sampled_id,probabilities:actual.probabilities})
        const capture=(sample.condition==='retain'&&sample.id==='empty'&&i===0)||
          (sample.id==='rain'&&i===12)||(sample.condition==='retain'&&sample.id==='long-note'&&i===0)||
          (sample.condition==='dedup'&&sample.id==='long-note'&&i===31)
        if(capture){
          const path='output/playwright/smalllm1707-formal/generation-'+sample.condition+'-'+sample.id+'-'+(i+1)+'.png'
          await widget.screenshot({path,animations:'disabled'});shots.push(path)
        }
      }
      assert(await widget.getByRole('button',{name:'下一步',exact:true}).isDisabled(),'last-step next disabled')
      await widget.getByRole('button',{name:'上一步',exact:true}).click()
      assert(await slider.inputValue()==='31','previous button')
      await widget.getByRole('button',{name:'下一步',exact:true}).click()
      assert(await slider.inputValue()==='32','next button')
      await widget.getByText('查看本份完整输出与检查点身份',{exact:true}).click()
      const identities=await widget.locator('.slm-identities code').allTextContents()
      assert(JSON.stringify(identities)===JSON.stringify([sample.raw_sha256,sample.checkpoint_sha256]),'complete output/checkpoint identities')
      await widget.getByText('查看本份完整输出与检查点身份',{exact:true}).click()
      await widget.getByText('查看当前记录与来源身份',{exact:true}).click()
      const record=JSON.parse(await widget.locator('.slm-record pre').textContent())
      assert(record.record.current_step.sampling_probability===sample.trace[31].sampling_probability,'original probability precision')
      assert(record.record.full_output.raw_hex===sample.raw_hex&&record.sources.length===26,'raw saved output and provenance')
      await widget.getByText('查看当前记录与来源身份',{exact:true}).click()
      checks.push({condition:sample.condition,prompt:sample.id,steps:observedSteps,completeOutputUnchanged:true,identities:true})
    }
    await widget.getByRole('button',{name:'复位本例',exact:true}).click()
    assert(await widget.getByRole('combobox',{name:'训练条件',exact:true}).inputValue()==='retain','condition reset')
    assert(await widget.getByRole('combobox',{name:'固定提示',exact:true}).inputValue()==='empty','prompt reset')
    assert(await widget.getByRole('slider',{name:'选择保存的采样步骤',exact:true}).inputValue()==='1','step reset')
    return {passed:DIAGNOSTIC_CHECK,checks,shots,diagnostics:page.smallLmQA}
  }catch(e){return {passed:false,error:String(e),checks,shots,diagnostics:page.smallLmQA}}
}'''
for condition in ['retain','dedup']:
    samples=[s for s in data['samples'] if s['condition']==condition]
    save('generation-'+condition+'.js',template.replace('GENERATION_DATA',json.dumps(samples,ensure_ascii=False)).replace('CONDITION_VALUE',json.dumps(condition)))
print(json.dumps({'material_cases':2,'generation_steps':256,'scripts':3}))
