async page => {
  const checks=[],assert=(ok,msg)=>{if(!ok)throw Error(msg)};
  try{
    await page.reload();await page.waitForFunction(()=>document.querySelectorAll('[data-video-mode]').length===7);
    assert((await page.locator('[data-video-mode="alignment"] h3').textContent()).includes('两轨各自归零'),'final alignment wording');
    assert((await page.locator('[data-video-mode="training"] .callout').textContent()).includes('每个微批的梯度和乘'),'final gradient wording');
    checks.push({finalWording:true});
    for(const [device,width,height] of [['desktop',1440,1000],['mobile',390,844]]){
      await page.setViewportSize({width,height});
      const dimensions=await page.evaluate(()=>({root:document.documentElement.scrollWidth,viewport:innerWidth,widgets:[...document.querySelectorAll('[data-video-mode]')].map(e=>({mode:e.dataset.videoMode,w:e.clientWidth,scroll:e.scrollWidth}))}));
      assert(dimensions.root<=dimensions.viewport&&dimensions.widgets.every(w=>w.scroll<=w.w+1),'final layout '+device);checks.push({device,dimensions});
      for(const [mode,bottom] of [['alignment',false],['training',true]]){
        await page.locator('[data-video-mode="'+mode+'"]').evaluate((e,b)=>{const r=e.getBoundingClientRect();scrollTo(0,scrollY+(b?r.bottom-innerHeight+50:r.top-90))},bottom);
        await page.waitForTimeout(120);await page.screenshot({path:'output/playwright/video1611/final-'+device+'-'+mode+'.png',fullPage:false});
      }
    }
    await page.getByRole('button',{name:'阅读设置',exact:true}).click();
    const font=page.getByRole('slider',{name:/^字号 /});await font.focus();await font.press('End');
    const size=await page.evaluate(()=>({font:getComputedStyle(document.querySelector('.vp-doc')).fontSize,viewport:innerWidth,root:document.documentElement.scrollWidth}));
    assert(size.font==='22px'&&size.root<=size.viewport,'font22 narrow');checks.push({font22:size});
    await page.getByRole('button',{name:'恢复默认',exact:true}).click();await page.keyboard.press('Escape');
    await page.getByRole('button',{name:'收藏本篇',exact:true}).click();await page.evaluate(()=>scrollTo(0,20000));
    await page.waitForFunction(()=>{const b=JSON.parse(localStorage.getItem('llm0-reading-bookmark:'+location.pathname)||'null');return b&&Math.abs(scrollY-20000)<3&&Math.abs(b.scrollY-scrollY)<3});
    const before=await page.evaluate(()=>({y:scrollY,bookmark:JSON.parse(localStorage.getItem('llm0-reading-bookmark:'+location.pathname))}));
    await page.reload();await page.waitForFunction(()=>Math.abs(scrollY-20000)<4);
    const after=await page.evaluate(()=>({y:scrollY,bookmark:JSON.parse(localStorage.getItem('llm0-reading-bookmark:'+location.pathname))}));
    assert(await page.getByRole('button',{name:'已收藏',exact:true}).count()===1,'favorite persisted');assert(Math.abs(before.y-after.y)<4,'scroll restored');checks.push({before,after,favoritePersisted:true});
    await page.getByRole('button',{name:'已收藏',exact:true}).click();await page.evaluate(()=>scrollTo(0,20000));
    await page.locator('.reading-progress').press('Enter');await page.waitForFunction(()=>scrollY===0);checks.push({progressKeyboardTop:true});
    await page.setViewportSize({width:1440,height:1000});
    await page.getByRole('navigation',{name:'Pager',exact:true}).getByRole('link',{name:'上一节 模型怎样发出声音并参与对话',exact:true}).click();
    await page.waitForURL('**/speech-generation-dialogue');
    await page.getByRole('navigation',{name:'Pager',exact:true}).getByRole('link',{name:'下一节 视频里的先后关系怎样保留',exact:true}).click();
    await page.waitForURL('**/video-time-evidence');await page.waitForFunction(()=>document.querySelectorAll('[data-video-mode]').length===7);checks.push({pager1610Roundtrip:true});
    const w=page.locator('[data-video-mode="training"]');
    await page.evaluate(()=>{window.qaClipboardDescriptor=Object.getOwnPropertyDescriptor(navigator.clipboard,'writeText');Object.defineProperty(navigator.clipboard,'writeText',{configurable:true,value:()=>Promise.reject(new Error('intentional QA clipboard denial'))})});
    try{
      await w.getByRole('button',{name:'复制当前记录',exact:true}).click();await w.getByRole('status').filter({hasText:'无法访问剪贴板'}).waitFor();
      await w.locator('summary').click();assert(await w.locator('pre').isVisible(),'manual fallback');checks.push({injectedClipboardDenial:true,manualRecordAvailable:true});await w.locator('summary').click();
    }finally{await page.evaluate(()=>{if(window.qaClipboardDescriptor)Object.defineProperty(navigator.clipboard,'writeText',window.qaClipboardDescriptor);else delete navigator.clipboard.writeText;delete window.qaClipboardDescriptor})}
    assert(Object.values(page.videoQA).every(a=>a.length===0),'diagnostics');
    return {passed:true,checks,diagnostics:page.videoQA};
  }catch(error){return {passed:false,error:String(error),checks,diagnostics:page.videoQA}}
}
