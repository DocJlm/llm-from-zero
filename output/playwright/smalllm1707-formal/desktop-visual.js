async page => {
  const checks=[],shots=[],assert=(v,m)=>{if(!v)throw Error(m)}
  const material=page.locator('.slm-lab[data-small-lm-mode="materials"]'),generation=page.locator('.slm-lab[data-small-lm-mode="generation"]')
  const capture=async(name,widget)=>{
    await page.setViewportSize({width:1440,height:2400})
    await widget.evaluate(e=>scrollTo({top:scrollY+e.getBoundingClientRect().top-100,behavior:'instant'}))
    const box=await widget.boundingBox()
    assert(box.y>=64&&box.y+box.height<=2400,'widget wholly below fixed navigation')
    const path='output/playwright/smalllm1707-formal/'+name+'.png'
    await widget.screenshot({path,animations:'disabled'});shots.push(path);checks.push({name,box})
  }
  try{
    for(const id of ['author','public']){
      await material.getByRole('combobox',{name:'选择材料',exact:true}).selectOption(id)
      await material.getByText('查看材料的清单身份与精确组',{exact:true}).click()
      await capture('clean-material-'+id,material)
      await material.getByText('查看材料的清单身份与精确组',{exact:true}).click()
    }
    for(const [condition,prompt,step] of [['retain','empty',1],['retain','rain',13],['dedup','rain',13],['retain','long-note',1],['dedup','long-note',32]]){
      await generation.getByRole('combobox',{name:'训练条件',exact:true}).selectOption(condition)
      await generation.getByRole('combobox',{name:'固定提示',exact:true}).selectOption(prompt)
      const slider=generation.getByRole('slider',{name:'选择保存的采样步骤',exact:true})
      await slider.focus();await slider.press('Home')
      if(step===32)await slider.press('End');else for(let i=1;i<step;i++)await slider.press('ArrowRight')
      await capture('clean-generation-'+condition+'-'+prompt+'-'+step,generation)
    }
    await material.getByRole('button',{name:'复位本例',exact:true}).click()
    await generation.getByRole('button',{name:'复位本例',exact:true}).click()
    await page.setViewportSize({width:1440,height:1000})
    return {passed:page.smallLmQA.errors.length===0&&page.smallLmQA.failedRequests.length===0&&page.smallLmQA.badResponses.length===0&&page.smallLmQA.console.every(m=>m.type==='warning'&&m.text==="The resource http://127.0.0.1:4196/llm-from-zero/assets/inter-roman-latin.Di8DUHzh.woff2 was preloaded using link preload but not used within a few seconds from the window's load event. Please make sure it has an appropriate `as` value and it is preloaded intentionally."),scope:'tall desktop viewport keeps the fixed navigation outside isolated widget screenshots; no product CSS or data changed',checks,shots,diagnostics:page.smallLmQA}
  }catch(e){return {passed:false,error:String(e),checks,shots,diagnostics:page.smallLmQA}}
}