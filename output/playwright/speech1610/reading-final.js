async page => {
  const checks=[],assert=(ok,msg)=>{if(!ok)throw Error(msg)};
  try{
    const font=page.getByRole('slider',{name:/^字号 /});
    await font.focus();await font.press('End');
    assert(await font.inputValue()==='22','font max');
    const r=await page.evaluate(()=>({width:innerWidth,root:document.documentElement.scrollWidth,
      articleFont:getComputedStyle(document.querySelector('.vp-doc')).fontSize,
      widgets:[...document.querySelectorAll('.generation-lab')].map(e=>({mode:e.dataset.generationMode,client:e.clientWidth,scroll:e.scrollWidth}))}));
    assert(r.root===r.width&&r.widgets.every(w=>w.scroll<=w.client+1),'font22 layout');
    assert(parseFloat(r.articleFont)===22,'article font applied');
    checks.push({font22:r});
    await page.getByRole('button',{name:'恢复默认',exact:true}).click();await page.keyboard.press('Escape');
    await page.getByRole('button',{name:'收藏本篇',exact:true}).click();
    await page.evaluate(()=>window.scrollTo(0,20000));
    await page.waitForFunction(()=>{
      const b=JSON.parse(localStorage.getItem('llm0-reading-bookmark:'+location.pathname)||'null');
      return b&&Math.abs(scrollY-20000)<3&&Math.abs(b.scrollY-scrollY)<3;
    });
    const before=await page.evaluate(()=>({y:scrollY,bookmark:JSON.parse(localStorage.getItem('llm0-reading-bookmark:'+location.pathname))}));
    await page.reload();
    await page.waitForFunction(()=>Math.abs(scrollY-20000)<4);
    const after=await page.evaluate(()=>({y:scrollY,bookmark:JSON.parse(localStorage.getItem('llm0-reading-bookmark:'+location.pathname))}));
    assert(await page.getByRole('button',{name:'已收藏',exact:true}).count()===1,'favorite persisted');
    assert(Math.abs(before.y-after.y)<4,'reading position restored');
    checks.push({before,after,favoritePersisted:true});
    await page.getByRole('button',{name:'已收藏',exact:true}).click();
    // Clicking the toolbar may scroll upward; move down again to exercise the progress button.
    await page.evaluate(()=>window.scrollTo(0,20000));
    await page.locator('.reading-progress').press('Enter');
    await page.waitForFunction(()=>scrollY===0);
    checks.push({progressKeyboardTop:0});
    await page.setViewportSize({width:1440,height:1000});
    await page.getByRole('navigation',{name:'Pager',exact:true}).getByRole('link',{name:'上一节 从声音帧到一段转写',exact:true}).click();
    await page.waitForURL('**/speech-recognition');
    await page.waitForFunction(()=>document.querySelector('.vp-doc h1')?.textContent.includes('从声音帧到一段转写'));
    const pager=page.getByRole('navigation',{name:'Pager',exact:true});
    await pager.getByRole('link',{name:'下一节 模型怎样发出声音并参与对话',exact:true}).waitFor();
    assert(await page.getByRole('navigation',{name:'相关讲解与实验',exact:true}).getByRole('link',{name:'模型怎样发出声音并参与对话',exact:true}).count()===1,'1609 backlink');
    checks.push({previous:page.url(),pager:await pager.innerText(),relatedBacklink:true});
    await pager.getByRole('link',{name:'下一节 模型怎样发出声音并参与对话',exact:true}).click();
    await page.waitForURL('**/speech-generation-dialogue');
    await page.waitForFunction(()=>document.querySelector('.vp-doc h1')?.textContent.includes('模型怎样发出声音'));
    await page.getByRole('navigation',{name:'相关讲解与实验',exact:true}).getByRole('link',{name:'声音怎样变成模型输入',exact:true}).click();
    await page.waitForURL('**/audio-inputs');
    await page.waitForFunction(()=>document.querySelector('.vp-doc h1')?.textContent.includes('声音怎样变成模型输入'));
    const related=page.getByRole('navigation',{name:'相关讲解与实验',exact:true});
    await related.getByRole('link',{name:'模型怎样发出声音并参与对话',exact:true}).waitFor();
    checks.push({audioPage:page.url(),relatedBacklink:true});
    await related.getByRole('link',{name:'模型怎样发出声音并参与对话',exact:true}).click();
    await page.waitForURL('**/speech-generation-dialogue');
    await page.waitForFunction(()=>document.querySelectorAll('.generation-lab').length===8);
    page.speechQA.checks.push(...checks);
    return{passed:true,checks,url:page.url(),diagnostics:{errors:page.speechQA.errors,warnings:page.speechQA.warnings,badResponses:page.speechQA.badResponses}};
  }catch(error){page.speechQA.checks.push(...checks);return{passed:false,error:String(error),checks}}
}
