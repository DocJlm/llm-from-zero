async page => {
  const checks=[],shots=[],assert=(v,m)=>{if(!v)throw Error(m)};
  try{
    await page.getByRole('button',{name:'阅读设置',exact:true}).click();const settings=await page.locator('#reading-preferences').ariaSnapshot();assert(settings.includes('字号'),'reading panel observed');
    await page.setViewportSize({width:390,height:844});const font=page.getByRole('slider',{name:/^字号 /});await font.focus();await font.press('End');
    const size=await page.evaluate(()=>({font:getComputedStyle(document.querySelector('.vp-doc')).fontSize,width:document.documentElement.scrollWidth,viewport:innerWidth}));assert(size.font==='22px'&&size.width<=size.viewport,'mobile large text');checks.push({largeFont:size});
    const shot='output/playwright/video-generation1616-formal/mobile-reading-settings.png';await page.screenshot({path:shot});shots.push(shot);
    await page.getByRole('button',{name:'恢复默认',exact:true}).click();await page.keyboard.press('Escape');
    await page.getByRole('button',{name:'收藏本篇',exact:true}).click();await page.evaluate(()=>scrollTo({top:20000,behavior:'instant'}));
    await page.waitForFunction(()=>{const b=JSON.parse(localStorage.getItem('llm0-reading-bookmark:'+location.pathname)||'null');return b&&Math.abs(scrollY-20000)<3&&Math.abs(b.scrollY-scrollY)<3});
    const before=await page.evaluate(()=>({y:scrollY,bookmark:JSON.parse(localStorage.getItem('llm0-reading-bookmark:'+location.pathname))}));
    await page.reload();await page.waitForFunction(()=>Math.abs(scrollY-20000)<4);
    const after=await page.evaluate(()=>({y:scrollY,bookmark:JSON.parse(localStorage.getItem('llm0-reading-bookmark:'+location.pathname))}));
    assert(await page.getByRole('button',{name:'已收藏',exact:true}).count()===1,'favorite survives reload');checks.push({bookmark:{before,after},favoritePersists:true});
    await page.getByRole('button',{name:'已收藏',exact:true}).click();await page.locator('.reading-progress').press('Enter');await page.waitForFunction(()=>scrollY===0);checks.push({progressKeyboardToTop:true});
    await page.setViewportSize({width:1440,height:1000});
    await page.getByRole('navigation',{name:'Pager',exact:true}).getByRole('link',{name:'上一节 从噪声走向数据，速度该怎样学习',exact:true}).click();await page.waitForURL('**/flow-matching');
    const pager=await page.getByRole('navigation',{name:'Pager',exact:true}).ariaSnapshot();assert(pager.includes('下一节 怎样让生成的画面连续发生'),'previous next link');
    const related=page.getByRole('navigation',{name:'相关讲解与实验',exact:true}).getByRole('link',{name:'怎样让生成的画面连续发生',exact:true});assert(await related.count()===1,'previous backlink');
    await related.click();await page.waitForURL('**/video-generation');await page.waitForFunction(()=>document.querySelectorAll('[data-video-generation-mode]').length===6);checks.push({pager,backlinkRoundtrip:true});
    assert(Object.values(page.videoFormalQA).every(a=>!a.length),'diagnostics');return {passed:true,checks,shots,diagnostics:page.videoFormalQA};
  }catch(e){return {passed:false,error:String(e),checks,shots,diagnostics:page.videoFormalQA}}
}
