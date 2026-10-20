async page => {
  const expected=[{"id": "author", "title": "原创工程材料", "raw_records": 30, "statistics": {"train-retain": {"documents": 22, "normalized_bytes": 3901, "stream_tokens": 3945, "document_eos_targets": 22}, "train-dedup": {"documents": 16, "normalized_bytes": 2827, "stream_tokens": 2859, "document_eos_targets": 16}, "validation": {"documents": 4, "normalized_bytes": 765, "stream_tokens": 773, "document_eos_targets": 4}, "test": {"documents": 4, "normalized_bytes": 747, "stream_tokens": 755, "document_eos_targets": 4}}, "exact_groups": [{"sha256": "19981b2bbcdd4f02e090662978ab610eee1b95fcedd75208c0ef1989922a5a60", "ids": ["tea1", "tea1-copy1", "tea1-copy2", "tea1-copy3"]}, {"sha256": "96044afb45067068a92b2b53655d3dbc41c943b4afdc0ff0718b60eef5917ed2", "ids": ["tea2", "tea2-copy1", "tea2-copy2", "tea2-copy3"]}], "cross_split_quarantined_ids": [], "copies_removed": 6, "arms_identical": false, "independent_reconstruction_passed": true, "prepared_manifest_sha256": "f3b7fe1047af8dae67f0858385d2f6d6922b88e63ed5e7f26f4bacfa1d88765f", "scope": "作者写过全部短文，test只是工程角色；训练流有差别，不构成去重效果估计。", "decision": "两训练流有差别，已用于CPU工程检查", "test_role": "工程test"}, {"id": "public", "title": "固定公开子集", "raw_records": 22000, "statistics": {"train-retain": {"documents": 15902, "normalized_bytes": 14170150, "stream_tokens": 14201954, "document_eos_targets": 15902}, "train-dedup": {"documents": 15902, "normalized_bytes": 14170150, "stream_tokens": 14201954, "document_eos_targets": 15902}, "validation": {"documents": 4098, "normalized_bytes": 3639353, "stream_tokens": 3647549, "document_eos_targets": 4098}, "test": {"documents": 2000, "normalized_bytes": 1585638, "stream_tokens": 1589638, "document_eos_targets": 2000}}, "exact_groups": [], "cross_split_quarantined_ids": [], "copies_removed": 0, "arms_identical": true, "independent_reconstruction_passed": true, "prepared_manifest_sha256": "6dec1b5cfc9f2ae5a070b33c9f502b8a7df487c8fd6b0ef730d8293ad2e3b6bc", "scope": "原train前20,000篇与原valid前2,000篇；前缀选择有顺序偏差，近重复和生成来源关系仍未知。", "decision": "两训练流相同，去重效果比较未启动", "test_role": "确认材料（未评分）"}],checks=[],shots=[],assert=(v,m)=>{if(!v)throw Error(m)}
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
    return {passed:page.smallLmQA.errors.length===0&&page.smallLmQA.failedRequests.length===0&&page.smallLmQA.badResponses.length===0&&page.smallLmQA.console.every(m=>m.type==='warning'&&m.text==="The resource http://127.0.0.1:4196/llm-from-zero/assets/inter-roman-latin.Di8DUHzh.woff2 was preloaded using link preload but not used within a few seconds from the window's load event. Please make sure it has an appropriate `as` value and it is preloaded intentionally."),checks,shots,diagnostics:page.smallLmQA}
  }catch(e){return {passed:false,error:String(e),checks,shots,diagnostics:page.smallLmQA}}
}