async page => {
  const checks=[],shots=[],assert=(ok,m)=>{if(!ok)throw Error(m)};
  const menu=()=>page.getByRole('button',{name:'目录',exact:true});
  const sidebar=()=>page.getByRole('navigation',{name:'Sidebar Navigation',exact:true});
  const current=()=>sidebar().getByRole('link',{name:'从噪声到图片，扩散在学什么',exact:true});
  const closed=()=>page.waitForFunction(()=>document.querySelector('button[aria-controls="VPSidebarNav"]')?.getAttribute('aria-expanded')==='false');
  try {
    await page.goto('http://127.0.0.1:4182/llm-from-zero/zh-cn/course/16-multimodal/image-diffusion');
    await page.waitForFunction(()=>document.querySelectorAll('[data-diffusion-mode]').length===7);
    await page.setViewportSize({width:390,height:844});
    await menu().click();assert((await sidebar().ariaSnapshot()).includes('从噪声到图片，扩散在学什么'),'fresh current sidebar item');await current().click();await closed();
    checks.push({samePagePointerCloses:true});
    await menu().click();await current().focus();await current().press('Enter');await closed();
    assert(await menu().evaluate(e=>document.activeElement===e),'keyboard focus returned');checks.push({samePageEnterCloses:true,focusReturned:true});
    await menu().click();await sidebar().getByRole('link',{name:'视频里的先后关系怎样保留',exact:true}).click();await page.waitForURL('**/video-time-evidence');await closed();
    await menu().click();assert((await sidebar().ariaSnapshot()).includes('从噪声到图片，扩散在学什么'),'fresh previous-page sidebar item');await current().click();await page.waitForURL('**/image-diffusion');await closed();
    checks.push({crossPageSidebarRoundtrip:true});
    await page.getByRole('button',{name:'这一页',exact:true}).click();
    const links=page.getByRole('link',{name:'8. 把公式接成一组完整实验',exact:true});let target=null;for(const l of await links.all())if(await l.isVisible()){target=l;break}assert(target,'mobile outline target');await target.click();
    await page.waitForFunction(()=>location.hash.startsWith('#_8-'));await menu().click();await current().click();await closed();await page.waitForFunction(()=>!location.hash);
    checks.push({samePageFromAnchorCloses:true,normalRouterActionPreserved:true});
    await page.screenshot({path:'output/playwright/diffusion1612-formal/mobile-sidebar-fixed.png',fullPage:false});shots.push('output/playwright/diffusion1612-formal/mobile-sidebar-fixed.png');
    const w=page.locator('[data-diffusion-mode="posterior"]');await w.getByRole('button',{name:'观测0.45',exact:true}).click();let r=JSON.parse(await w.locator('.raw-record pre').textContent()).result;assert(Math.abs(r.p_plus-.8807970779778824)<1e-12,'widget clicks unaffected');await w.getByRole('button',{name:'恢复本例',exact:true}).click();checks.push({widgetClickUnaffected:true});
    await page.getByRole('button',{name:'收藏本篇',exact:true}).click();assert(await page.getByRole('button',{name:'已收藏',exact:true}).count()===1,'favorite click unaffected');await page.getByRole('button',{name:'已收藏',exact:true}).click();checks.push({favoriteClickUnaffected:true});
    for(const [width,height] of [[390,844],[1440,1000]]){
      await page.setViewportSize({width,height});const bounds=await page.evaluate(()=>({root:document.documentElement.scrollWidth,width:innerWidth,modes:document.querySelectorAll('[data-diffusion-mode]').length,math:document.querySelectorAll('.vp-doc .katex').length,display:document.querySelectorAll('.vp-doc .katex-display').length}));
      assert(bounds.root<=bounds.width&&bounds.modes===7&&bounds.math===609&&bounds.display===129,'final bounds/counts');checks.push(bounds);
    }
    await page.getByRole('navigation',{name:'Sidebar Navigation',exact:true}).getByRole('link',{name:'从噪声到图片，扩散在学什么',exact:true}).click();
    assert(await page.getByRole('navigation',{name:'Sidebar Navigation',exact:true}).isVisible(),'desktop sidebar retained');checks.push({desktopSidebarRetained:true});
    assert(Object.values(page.formalDiffusionQA).every(a=>a.length===0),'final diagnostics');
    return {passed:true,checks,shots,diagnostics:page.formalDiffusionQA};
  }catch(error){return {passed:false,error:String(error),checks,shots,diagnostics:page.formalDiffusionQA}}
}
