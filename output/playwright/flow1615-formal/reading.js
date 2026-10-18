async page => {
  const checks=[],shots=[],assert=(v,m)=>{if(!v)throw Error(m)};
  try{
    await page.getByRole('button',{name:'阅读设置',exact:true}).click();
    const settings=await page.locator('#reading-preferences').ariaSnapshot();assert(settings.includes('字号'),'fresh reading controls');
    await page.setViewportSize({width:390,height:844});const font=page.getByRole('slider',{name:/^字号 /});await font.focus();await font.press('End');
    const enlarged=await page.evaluate(()=>({font:getComputedStyle(document.querySelector('.vp-doc')).fontSize,root:document.documentElement.scrollWidth,viewport:innerWidth}));
    assert(enlarged.font==='22px'&&enlarged.root<=enlarged.viewport,'22px mobile reading');checks.push({font22:enlarged});
    await page.screenshot({path:'output/playwright/flow1615-formal/mobile-font22.png',fullPage:false});shots.push('output/playwright/flow1615-formal/mobile-font22.png');
    await page.getByRole('button',{name:'恢复默认',exact:true}).click();await page.keyboard.press('Escape');
    await page.getByRole('button',{name:'收藏本篇',exact:true}).click();await page.evaluate(()=>scrollTo(0,20000));
    await page.waitForFunction(()=>{const b=JSON.parse(localStorage.getItem('llm0-reading-bookmark:'+location.pathname)||'null');return b&&Math.abs(scrollY-20000)<3&&Math.abs(b.scrollY-scrollY)<3});
    const before=await page.evaluate(()=>({y:scrollY,bookmark:JSON.parse(localStorage.getItem('llm0-reading-bookmark:'+location.pathname))}));
    await page.reload();await page.waitForFunction(()=>Math.abs(scrollY-20000)<4);
    const after=await page.evaluate(()=>({y:scrollY,bookmark:JSON.parse(localStorage.getItem('llm0-reading-bookmark:'+location.pathname))}));
    assert(await page.getByRole('button',{name:'已收藏',exact:true}).count()===1,'favorite persists');assert(Math.abs(before.y-after.y)<4,'position restored');checks.push({bookmark:{before,after},favoritePersisted:true});
    await page.getByRole('button',{name:'已收藏',exact:true}).click();await page.locator('.reading-progress').press('Enter');await page.waitForFunction(()=>scrollY===0);checks.push({progressKeyboardToTop:true});
    await page.screenshot({path:'output/playwright/flow1615-formal/mobile-page-top.png',fullPage:false});shots.push('output/playwright/flow1615-formal/mobile-page-top.png');
    await page.setViewportSize({width:1440,height:1000});
    await page.getByRole('navigation',{name:'Pager',exact:true}).getByRole('link',{name:'上一节 把去噪网络换成Transformer',exact:true}).click();await page.waitForURL('**/diffusion-transformer');
    const previousPager=await page.getByRole('navigation',{name:'Pager',exact:true}).ariaSnapshot();
    assert(previousPager.includes('下一节 从噪声走向数据，速度该怎样学习'),'fresh next-page entry');
    const related=page.getByRole('navigation',{name:'相关讲解与实验',exact:true}).getByRole('link',{name:'从噪声走向数据，速度该怎样学习',exact:true});
    assert(await related.count()===1,'previous related backlink');
    await page.getByRole('navigation',{name:'Pager',exact:true}).getByRole('link',{name:'下一节 从噪声走向数据，速度该怎样学习',exact:true}).click();await page.waitForURL('**/flow-matching');
    await page.waitForFunction(()=>document.querySelectorAll('[data-flow-mode]').length===6);checks.push({pager1614Roundtrip:true,previousRelatedBacklink:true,previousPager});
    const href=await page.getByRole('navigation',{name:'相关讲解与实验',exact:true}).getByRole('link',{name:'打开配套实验源码',exact:true}).getAttribute('href');
    assert(href.endsWith('/labs/111-flow-matching/README.md'),'Lab111 source link');checks.push({lab111SourceLink:href});
    assert(Object.values(page.formalFlowQA).every(a=>a.length===0),'diagnostics');return {passed:true,checks,shots,diagnostics:page.formalFlowQA};
  }catch(error){return {passed:false,error:String(error),checks,shots,diagnostics:page.formalFlowQA}}
}
