async page => {
  const checks=[],shots=[],assert=(v,m)=>{if(!v)throw Error(m)};
  const capture=async name=>{const p=`output/playwright/video-generation1616-formal/${name}.png`;await page.screenshot({path:p});shots.push(p)};
  try{
    await page.getByRole('navigation',{name:'相关讲解与实验',exact:true}).getByRole('link',{name:'从轨迹算例到视频生成实验',exact:true}).click();await page.waitForURL('**/labs/video-generation');
    await page.getByRole('heading',{name:'从轨迹算例到视频生成实验',exact:true}).waitFor();await page.evaluate(()=>scrollTo({top:0,behavior:'instant'}));await capture('lab-desktop-top');
    const lab=await page.locator('.vp-doc').evaluate(e=>({h2:e.querySelectorAll('h2').length,code:e.querySelectorAll('pre').length,brokenMath:e.querySelectorAll('.katex-error').length}));assert(lab.h2===8&&lab.code===9&&lab.brokenMath===0,'lab structure');checks.push({lab});
    await page.setViewportSize({width:390,height:844});
    await page.waitForFunction(()=>{const s=document.querySelector('.VPSidebar');return !s||s.getBoundingClientRect().right<=1});
    await page.evaluate(()=>scrollTo({top:0,behavior:'instant'}));await capture('lab-mobile-top');
    const menu=page.getByRole('button',{name:'目录',exact:true});assert(await menu.count()===1,'mobile menu observed');await menu.click();
    const sidebar=page.locator('#VPSidebarNav');await sidebar.waitFor({state:'visible'});const snap=await sidebar.ariaSnapshot();assert(snap.includes('从轨迹算例到视频生成实验'),'lab sidebar entry');
    await sidebar.getByRole('link',{name:'从轨迹算例到视频生成实验',exact:true}).click();await page.waitForFunction(()=>!document.querySelector('.VPSidebar.open'));checks.push({mobileCurrentPageMenuCloses:true});
    const code=page.locator('.vp-doc pre').first();await code.evaluate(e=>scrollTo({top:scrollY+e.getBoundingClientRect().top-150,behavior:'instant'}));
    const codeMetrics=await code.evaluate(e=>({client:e.clientWidth,scroll:e.scrollWidth,tabindex:e.getAttribute('tabindex'),overflow:getComputedStyle(e).overflowX}));assert(codeMetrics.scroll>codeMetrics.client&&codeMetrics.overflow==='auto','long commands scroll locally');
    await code.focus();await code.press('ArrowRight');await page.waitForFunction(()=>document.querySelector('.vp-doc pre').scrollLeft>0);checks.push({commandScroll:codeMetrics,keyboardScroll:true});await capture('lab-mobile-command');
    await page.setViewportSize({width:1440,height:1000});
    await page.getByRole('navigation',{name:'Main Navigation',exact:true}).getByRole('link',{name:'实验手册',exact:true}).click();await page.waitForURL('**/zh-cn/labs/');
    const dir=page.locator('.content-directory');await dir.getByRole('searchbox',{name:'筛选本目录',exact:true}).fill('从轨迹算例到视频生成实验');const result=dir.locator('.directory-group a');assert(await result.count()===1,'lab directory result');await result.click();await page.waitForURL('**/labs/video-generation');
    const back=page.locator('.vp-doc').getByRole('link',{name:'视频生成课程',exact:true});await back.click();await page.waitForURL('**/course/16-multimodal/video-generation');checks.push({labDirectoryAndCourseBacklink:true});
    assert(Object.values(page.videoFormalQA).every(a=>!a.length),'diagnostics');return {passed:true,checks,shots,diagnostics:page.videoFormalQA};
  }catch(e){return {passed:false,error:String(e),checks,shots,diagnostics:page.videoFormalQA}}
}
