async page => {
  const checks=[],shots=[],assert=(v,m)=>{if(!v)throw Error(m)};
  const menu=()=>page.getByRole('button',{name:'目录',exact:true}),sidebar=()=>page.getByRole('navigation',{name:'Sidebar Navigation',exact:true});
  const current=()=>sidebar().getByRole('link',{name:'从噪声走向数据，速度该怎样学习',exact:true});
  const closed=()=>page.waitForFunction(()=>document.querySelector('button[aria-controls="VPSidebarNav"]')?.getAttribute('aria-expanded')==='false');
  try{
    await page.setViewportSize({width:390,height:844});await menu().click();assert((await sidebar().ariaSnapshot()).includes('从噪声走向数据，速度该怎样学习'),'fresh current sidebar item');
    await current().click();await closed();checks.push({samePagePointerCloses:true});
    await menu().click();await current().focus();await current().press('Enter');await closed();assert(await menu().evaluate(e=>document.activeElement===e),'focus returned');checks.push({samePageEnterCloses:true,focusReturned:true});
    await menu().click();await sidebar().getByRole('link',{name:'把去噪网络换成Transformer',exact:true}).click();await page.waitForURL('**/diffusion-transformer');await closed();
    await menu().click();assert((await sidebar().ariaSnapshot()).includes('从噪声走向数据，速度该怎样学习'),'fresh previous sidebar');await current().click();await page.waitForURL('**/flow-matching');await closed();checks.push({crossPageSidebarRoundtrip:true});
    await page.getByRole('button',{name:'这一页',exact:true}).click();
    const links=page.getByRole('link',{name:'8. 从四个数开始，把完整实验接起来',exact:true});let target=null;for(const l of await links.all())if(await l.isVisible()){target=l;break}
    assert(target,'visible mobile outline');await target.click();await page.waitForFunction(()=>location.hash.startsWith('#_8-'));
    await menu().click();await current().click();await closed();await page.waitForFunction(()=>!location.hash);checks.push({outlineAnchorAndSamePageClose:true,normalRouterActionPreserved:true});
    await page.waitForFunction(()=>document.querySelector('#VPSidebarNav').getBoundingClientRect().right<=0);
    await page.screenshot({path:'output/playwright/flow1615-formal/mobile-sidebar-closed.png'});shots.push('output/playwright/flow1615-formal/mobile-sidebar-closed.png');
    const w=page.locator('[data-flow-mode="average"]');await w.getByRole('button',{name:'把预测改为条件平均',exact:true}).click();const r=JSON.parse(await w.locator('.raw-record pre').textContent()).result;
    assert(r.prediction===1&&r.expected_loss===3,'widget action after navigation');await w.getByRole('button',{name:'复位本例',exact:true}).click();checks.push({widgetClickUnaffected:true});
    await page.getByRole('button',{name:'收藏本篇',exact:true}).click();assert(await page.getByRole('button',{name:'已收藏',exact:true}).count()===1,'favorite click after navigation');await page.getByRole('button',{name:'已收藏',exact:true}).click();checks.push({favoriteClickUnaffected:true});
    for(const [width,height] of [[390,844],[1440,1000]]){
      await page.setViewportSize({width,height});const bounds=await page.evaluate(()=>({root:document.documentElement.scrollWidth,width:innerWidth,modes:document.querySelectorAll('[data-flow-mode]').length,math:document.querySelectorAll('.vp-doc .katex').length,displays:document.querySelectorAll('.vp-doc .katex-display').length}));
      assert(bounds.root<=bounds.width&&bounds.modes===6&&bounds.math===781&&bounds.displays===99,'final counts/bounds');checks.push(bounds);
    }
    await current().click();assert(await sidebar().isVisible(),'desktop sidebar kept');checks.push({desktopSidebarRetained:true});
    assert(Object.values(page.formalFlowQA).every(a=>a.length===0),'final diagnostics');return {passed:true,checks,shots,diagnostics:page.formalFlowQA};
  }catch(error){return {passed:false,error:String(error),checks,shots,diagnostics:page.formalFlowQA}}
}
