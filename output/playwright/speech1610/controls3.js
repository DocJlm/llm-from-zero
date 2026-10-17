async page => {
  const w=m=>page.locator('[data-generation-mode="'+m+'"]'),checks=[],assert=(ok,msg)=>{if(!ok)throw Error(msg)};
  const read=async m=>JSON.parse(await w(m).locator('.raw-record pre').textContent());
  try{
    for(const counts of [[2,6],[0,6],[6,0],[0,0],[8,8]]){
      await w('training').getByLabel('rank0有效目标').selectOption(String(counts[0]));
      await w('training').getByLabel('rank1有效目标').selectOption(String(counts[1]));
      await page.waitForTimeout(35);
      const r=(await read('training')).computed;
      const total=counts[0]+counts[1];
      assert(total?r.pooled===(2*counts[0]+4*counts[1])/total:r.pooled===null&&r.skipUpdate,'rank objective');
      checks.push({rankCounts:counts,pooled:r.pooled,naive:r.naiveRankMean,skip:r.skipUpdate});
    }
    await w('training').getByLabel('rank0有效目标').selectOption('2');
    await w('training').getByLabel('rank1有效目标').selectOption('6');
    await w('training').getByLabel('检查哪一层').selectOption('labels');
    for(const mode of ['condition','history','duration','codec','playback','cancel','quality','training']){
      await w(mode).getByRole('button',{name:'复制当前记录',exact:true}).click();
      await page.waitForFunction(mode=>document.querySelector('[data-generation-mode="'+mode+'"] [role=status]').textContent.includes('已复制'),mode);
      const clipboard=await page.evaluate(()=>navigator.clipboard.readText()),expected=await w(mode).locator('.raw-record pre').textContent();
      assert(JSON.stringify(JSON.parse(clipboard))===JSON.stringify(JSON.parse(expected)),'clipboard '+mode);
      checks.push({copy:mode,bytes:clipboard.length,parsedEqual:true});
    }
    await page.evaluate(()=>{
      window.speechClipboardDescriptor=Object.getOwnPropertyDescriptor(navigator.clipboard,'writeText');
      Object.defineProperty(navigator.clipboard,'writeText',{configurable:true,value:()=>Promise.reject(new Error('intentional QA clipboard denial'))});
    });
    try{
      await w('condition').getByRole('button',{name:'复制当前记录',exact:true}).click();
      await page.waitForFunction(()=>document.querySelector('[data-generation-mode=condition] [role=status]').textContent.includes('无法访问'));
      const summary=w('condition').locator('.raw-record summary');
      if(await summary.locator('..').getAttribute('open')===null)await summary.click();
      assert(await w('condition').locator('.raw-record pre').isVisible(),'fallback readable record');
      checks.push({clipboardDenied:true,manualRecordVisible:true});
      await summary.click();
    }finally{
      await page.evaluate(()=>{
        if(window.speechClipboardDescriptor)Object.defineProperty(navigator.clipboard,'writeText',window.speechClipboardDescriptor);
        else delete navigator.clipboard.writeText;
        delete window.speechClipboardDescriptor;
      });
    }
    await w('condition').getByRole('button',{name:'复制当前记录',exact:true}).click();
    await page.waitForFunction(()=>document.querySelector('[data-generation-mode=condition] [role=status]').textContent.includes('已复制'));
    const ids=await page.locator('.generation-lab [id]').evaluateAll(es=>es.map(e=>e.id));
    assert(new Set(ids).size===ids.length,'unique widget ids');
    checks.push({widgetIds:ids.length,unique:true});
    page.speechQA.checks.push(...checks);
    return{passed:true,checks,diagnostics:{errors:page.speechQA.errors,warnings:page.speechQA.warnings,badResponses:page.speechQA.badResponses}};
  }catch(error){page.speechQA.checks.push(...checks);return{passed:false,error:String(error),checks}}
}
