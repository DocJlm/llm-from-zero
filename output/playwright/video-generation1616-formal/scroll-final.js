async page => {
  const checks=[],shots=[],assert=(v,m)=>{if(!v)throw Error(m)};
  const capture=async name=>{const p=`output/playwright/video-generation1616-formal/${name}.png`;await page.screenshot({path:p});shots.push(p)};
  const settled=async()=>{await page.waitForFunction(()=>{const s=document.querySelector('.VPSidebar');return !s||s.getBoundingClientRect().right<=1});await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))))};
  try{
    await page.evaluate(()=>document.documentElement.classList.add('dark'));
    const answer=page.locator('.vp-doc details:not(.raw)').last(),formula=answer.locator('.katex-display').nth(1);
    await formula.focus();await formula.press('ArrowRight');await page.waitForFunction(()=>document.querySelector('.vp-doc details:not(.raw):last-of-type .katex-display')!==null);
    await page.waitForFunction(()=>[...document.querySelectorAll('.vp-doc details:not(.raw)')].at(-1).querySelectorAll('.katex-display')[1].scrollLeft>0);
    const metrics=await formula.evaluate(e=>({client:e.clientWidth,scroll:e.scrollWidth,left:e.scrollLeft,tabindex:e.tabIndex,overflow:getComputedStyle(e).overflowX}));assert(metrics.left>0&&metrics.overflow==='auto','keyboard formula scroll');checks.push({formulaScroll:metrics});
    await formula.evaluate(e=>scrollTo({top:scrollY+e.getBoundingClientRect().top-250,behavior:'instant'}));await settled();await capture('mobile320-dark-formula-scrolled');
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'no root overflow');
    await page.evaluate(()=>document.documentElement.classList.remove('dark'));await page.setViewportSize({width:390,height:844});
    await page.getByRole('navigation',{name:'相关讲解与实验',exact:true}).getByRole('link',{name:'从轨迹算例到视频生成实验',exact:true}).click();await page.waitForURL('**/labs/video-generation');await page.locator('.vp-doc h1').waitFor();
    await settled();const code=page.locator('.vp-doc pre').first();await code.evaluate(e=>scrollTo({top:scrollY+e.getBoundingClientRect().top-200,behavior:'instant'}));await code.focus();await code.press('ArrowRight');
    await page.waitForFunction(()=>document.querySelector('.vp-doc pre').scrollLeft>0);await settled();await capture('lab-mobile-command-settled');
    checks.push({labRoot:await page.evaluate(()=>({width:document.documentElement.scrollWidth,viewport:innerWidth,sidebarRight:document.querySelector('.VPSidebar').getBoundingClientRect().right}))});
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'lab no root overflow');
    await page.setViewportSize({width:1440,height:1000});await page.getByRole('button',{name:'搜索教程',exact:true}).click();await page.getByRole('searchbox').fill('从轨迹算例到视频生成实验');
    await page.waitForFunction(()=>[...document.querySelectorAll('.VPLocalSearchBox a')].some(e=>(e.getAttribute('href')||'').includes('/labs/video-generation')));checks.push({labIndexed:true});await page.keyboard.press('Escape');
    assert(Object.values(page.videoFormalQA).every(a=>!a.length),'all browser diagnostics');return {passed:true,checks,shots,diagnostics:page.videoFormalQA};
  }catch(e){return {passed:false,error:String(e),checks,shots,diagnostics:page.videoFormalQA}}
}
