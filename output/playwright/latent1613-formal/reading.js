async page => {
  const checks=[],shots=[],assert=(ok,m)=>{if(!ok)throw Error(m)};
  try{
    // Open the real reading settings panel and inspect its controls before editing.
    await page.getByRole('button',{name:'阅读设置',exact:true}).click();
    const settings=await page.locator('#reading-preferences').ariaSnapshot();assert(settings.includes('字号'),'settings control observed');
    await page.setViewportSize({width:390,height:844});
    const font=page.getByRole('slider',{name:/^字号 /});await font.focus();await font.press('End');
    const enlarged=await page.evaluate(()=>({font:getComputedStyle(document.querySelector('.vp-doc')).fontSize,root:document.documentElement.scrollWidth,viewport:innerWidth}));
    assert(enlarged.font==='22px'&&enlarged.root<=enlarged.viewport,'22px mobile font');checks.push({font22:enlarged});
    await page.screenshot({path:'output/playwright/latent1613-formal/mobile-font22.png',fullPage:false});shots.push('output/playwright/latent1613-formal/mobile-font22.png');
    await page.getByRole('button',{name:'恢复默认',exact:true}).click();await page.keyboard.press('Escape');
    await page.getByRole('button',{name:'收藏本篇',exact:true}).click();await page.evaluate(()=>scrollTo(0,20000));
    await page.waitForFunction(()=>{const b=JSON.parse(localStorage.getItem('llm0-reading-bookmark:'+location.pathname)||'null');return b&&Math.abs(scrollY-20000)<3&&Math.abs(b.scrollY-scrollY)<3});
    const before=await page.evaluate(()=>({y:scrollY,bookmark:JSON.parse(localStorage.getItem('llm0-reading-bookmark:'+location.pathname))}));
    await page.reload();await page.waitForFunction(()=>Math.abs(scrollY-20000)<4);
    const after=await page.evaluate(()=>({y:scrollY,bookmark:JSON.parse(localStorage.getItem('llm0-reading-bookmark:'+location.pathname))}));
    assert(await page.getByRole('button',{name:'已收藏',exact:true}).count()===1,'favorite retained');assert(Math.abs(before.y-after.y)<4,'position restored');checks.push({bookmark: {before,after},favoritePersisted:true});
    await page.getByRole('button',{name:'已收藏',exact:true}).click();await page.evaluate(()=>scrollTo(0,20000));
    await page.locator('.reading-progress').press('Enter');await page.waitForFunction(()=>scrollY===0);checks.push({progressKeyboardToTop:true});
    await page.screenshot({path:'output/playwright/latent1613-formal/mobile-page-top.png',fullPage:false});shots.push('output/playwright/latent1613-formal/mobile-page-top.png');
    await page.setViewportSize({width:1440,height:1000});
    await page.getByRole('navigation',{name:'Pager',exact:true}).getByRole('link',{name:'上一节 从噪声到图片，扩散在学什么',exact:true}).click();
    await page.waitForURL('**/image-diffusion');
    const priorPagerSnapshot=await page.getByRole('navigation',{name:'Pager',exact:true}).ariaSnapshot();
    assert(priorPagerSnapshot.includes('下一节 怎样在潜空间按条件生成图片'),'fresh previous-page next link');
    const related=page.getByRole('navigation',{name:'相关讲解与实验',exact:true}).getByRole('link',{name:'怎样在潜空间按条件生成图片',exact:true});
    assert(await related.count()===1,'previous page backlink');
    await page.getByRole('navigation',{name:'Pager',exact:true}).getByRole('link',{name:'下一节 怎样在潜空间按条件生成图片',exact:true}).click();
    await page.waitForURL('**/latent-image-generation');await page.waitForFunction(()=>document.querySelectorAll('[data-latent-mode]').length===6);
    checks.push({pager1612Roundtrip:true,previousRelatedBacklink:true,priorPagerSnapshot});
    assert((await page.getByRole('navigation',{name:'相关讲解与实验',exact:true}).getByRole('link',{name:'打开配套实验源码',exact:true}).getAttribute('href')).endsWith('/labs/109-latent-image-generation/README.md'),'lab109 source destination');checks.push({lab109SourceLink:true});
    assert(Object.values(page.formalLatentQA).every(a=>a.length===0),'diagnostics');
    return {passed:true,checks,shots,diagnostics:page.formalLatentQA};
  }catch(error){return {passed:false,error:String(error),checks,shots,diagnostics:page.formalLatentQA}}
}
