async page => {
  const checks=[],rows=[],shots=[],assert=(v,m)=>{if(!v)throw Error(m)};
  try{
    await page.setViewportSize({width:390,height:844});
    const answers=page.locator('summary').filter({hasText:'展开完整解答'});
    for(const answer of await answers.all())if(!await answer.locator('..').evaluate(e=>e.open))await answer.click();
    const formulas=page.locator('.vp-doc .katex-display');assert(await formulas.count()===99,'99 display formulas');
    for(let i=0;i<99;i++){
      const e=formulas.nth(i);
      const edges=await e.evaluate(el=>{
        el.scrollTo({left:0,behavior:'instant'});
        const outer=el.getBoundingClientRect(),bases=[...el.querySelector('.katex-html').children];
        const first=bases[0].getBoundingClientRect();
        const left={scroll:el.scrollLeft,outer:outer.left,first:first.left};
        el.scrollTo({left:el.scrollWidth,behavior:'instant'});
        const last=bases.at(-1).getBoundingClientRect();
        const right={scroll:el.scrollLeft,outer:outer.right,last:last.right};
        const width=el.clientWidth,scrollWidth=el.scrollWidth;
        el.scrollTo({left:0,behavior:'instant'});
        return {width,scrollWidth,left,right};
      });
      assert(edges.left.scroll===0&&edges.left.first>=edges.left.outer-1,'left edge inaccessible '+i);
      assert(edges.right.last<=edges.right.outer+1,'right edge inaccessible '+i);rows.push({index:i,...edges});
    }
    checks.push({all99DisplayFormulaLeftAndRightEndsAccessible:true,wide:rows.filter(r=>r.scrollWidth>r.width).length});
    const firstPanel=answers.first().locator('..');
    await firstPanel.evaluate(e=>scrollTo(0,scrollY+e.getBoundingClientRect().top-90));
    await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
    await page.screenshot({path:'output/playwright/flow1615-formal/mobile-answer1-left.png'});shots.push('output/playwright/flow1615-formal/mobile-answer1-left.png');
    const formula=firstPanel.locator('.katex-display').nth(3);
    await formula.evaluate(e=>{e.scrollTo({left:e.scrollWidth,behavior:'instant'});scrollTo(0,scrollY+e.getBoundingClientRect().top-150)});
    await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
    await page.screenshot({path:'output/playwright/flow1615-formal/mobile-answer1-right.png'});shots.push('output/playwright/flow1615-formal/mobile-answer1-right.png');
    await formula.evaluate(e=>e.scrollTo({left:0,behavior:'instant'}));
    assert(Object.values(page.formalFlowQA).every(a=>a.length===0),'diagnostics');
    return {passed:true,checks,rows,shots,diagnostics:page.formalFlowQA,
      scope:'new edge-access check after image concern; original keyboard scrolling proof remains; no source or style mutation'};
  }catch(error){return {passed:false,error:String(error),checks,rows,shots,diagnostics:page.formalFlowQA}}
}
