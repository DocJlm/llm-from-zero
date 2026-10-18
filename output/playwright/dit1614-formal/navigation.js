async page => {
  const checks=[],shots=[],assert=(ok,m)=>{if(!ok)throw Error(m)};
  const menu=()=>page.getByRole('button',{name:'目录',exact:true});
  const sidebar=()=>page.getByRole('navigation',{name:'Sidebar Navigation',exact:true});
  const current=()=>sidebar().getByRole('link',{name:'把去噪网络换成Transformer',exact:true});
  const closed=()=>page.waitForFunction(()=>document.querySelector('button[aria-controls="VPSidebarNav"]')?.getAttribute('aria-expanded')==='false');
  try {
    await page.goto('http://127.0.0.1:4184/llm-from-zero/zh-cn/course/16-multimodal/diffusion-transformer');
    await page.waitForFunction(()=>document.querySelectorAll('[data-dit-mode]').length===6);
    await page.setViewportSize({width:390,height:844});
    await menu().click();assert((await sidebar().ariaSnapshot()).includes('把去噪网络换成Transformer'),'fresh current sidebar item');await current().click();await closed();
    checks.push({samePagePointerCloses:true});
    await menu().click();await current().focus();await current().press('Enter');await closed();
    assert(await menu().evaluate(e=>document.activeElement===e),'keyboard focus returned');checks.push({samePageEnterCloses:true,focusReturned:true});
    await menu().click();await sidebar().getByRole('link',{name:'怎样在潜空间按条件生成图片',exact:true}).click();await page.waitForURL('**/latent-image-generation');await closed();
    await menu().click();assert((await sidebar().ariaSnapshot()).includes('把去噪网络换成Transformer'),'fresh previous-page sidebar item');await current().click();await page.waitForURL('**/diffusion-transformer');await closed();
    checks.push({crossPageSidebarRoundtrip:true});
    await page.getByRole('button',{name:'这一页',exact:true}).click();
    const links=page.getByRole('link',{name:'8. 从一块数组走到可以复查的完整实验',exact:true});let target=null;for(const l of await links.all())if(await l.isVisible()){target=l;break}assert(target,'mobile outline target');await target.click();
    await page.waitForFunction(()=>location.hash.startsWith('#_8-'));await menu().click();await current().click();await closed();await page.waitForFunction(()=>!location.hash);
    checks.push({samePageFromAnchorCloses:true,normalRouterActionPreserved:true});
    await page.screenshot({path:'output/playwright/dit1614-formal/mobile-sidebar-fixed.png',fullPage:false});shots.push('output/playwright/dit1614-formal/mobile-sidebar-fixed.png');
    const w=page.locator('[data-dit-mode="guidance"]');await w.getByRole('button',{name:'观察s=1',exact:true}).click();let r=JSON.parse(await w.locator('.raw-record pre').textContent()).result;assert(r.valid_execution&&r.branches===1&&r.effective_noise[0]===1,'widget clicks unaffected');await w.getByRole('button',{name:'复位本例',exact:true}).click();checks.push({widgetClickUnaffected:true});
    await page.getByRole('button',{name:'收藏本篇',exact:true}).click();assert(await page.getByRole('button',{name:'已收藏',exact:true}).count()===1,'favorite click unaffected');await page.getByRole('button',{name:'已收藏',exact:true}).click();checks.push({favoriteClickUnaffected:true});
    for(const [width,height] of [[390,844],[1440,1000]]){
      await page.setViewportSize({width,height});const bounds=await page.evaluate(()=>({root:document.documentElement.scrollWidth,width:innerWidth,modes:document.querySelectorAll('[data-dit-mode]').length,math:document.querySelectorAll('.vp-doc .katex').length,display:document.querySelectorAll('.vp-doc .katex-display').length}));
      assert(bounds.root<=bounds.width&&bounds.modes===6&&bounds.math===568&&bounds.display===96,'final bounds/counts');checks.push(bounds);
    }
    await page.getByRole('navigation',{name:'Sidebar Navigation',exact:true}).getByRole('link',{name:'把去噪网络换成Transformer',exact:true}).click();
    assert(await page.getByRole('navigation',{name:'Sidebar Navigation',exact:true}).isVisible(),'desktop sidebar retained');checks.push({desktopSidebarRetained:true});
    assert(Object.values(page.formalDitQA).every(a=>a.length===0),'final diagnostics');
    return {passed:true,checks,shots,diagnostics:page.formalDitQA};
  }catch(error){return {passed:false,error:String(error),checks,shots,diagnostics:page.formalDitQA}}
}
