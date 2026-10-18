async page => {
  const checks=[],shots=[],assert=(ok,m)=>{if(!ok)throw Error(m)};
  async function shot(locator,name){
    await locator.evaluate(e=>scrollTo(0,scrollY+e.getBoundingClientRect().top-90));
    await page.waitForTimeout(100);
    const path='output/playwright/flow1615-formal/'+name+'.png';await page.screenshot({path,fullPage:false});shots.push(path);
  }
  try{
    const answers=page.locator('summary').filter({hasText:'展开完整解答'});
    assert(await answers.count()===6,'six worked answers');
    for(let i=0;i<6;i++)await answers.nth(i).click();
    assert(await answers.evaluateAll(es=>es.every(e=>e.parentElement.open)),'answers all open');checks.push({sixAnswersOpened:true});
    for(const [name,width,height] of [['desktop',1440,1000],['mobile',390,844]]){
      await page.setViewportSize({width,height});await page.waitForTimeout(150);
      const audit=await page.evaluate(()=>({viewport:innerWidth,root:document.documentElement.scrollWidth,
        math:[...document.querySelectorAll('.vp-doc .katex')].map(e=>({w:e.getBoundingClientRect().width,h:e.getBoundingClientRect().height})),
        displays:document.querySelectorAll('.vp-doc .katex-display').length,
        widgets:[...document.querySelectorAll('[data-flow-mode]')].map(e=>({mode:e.dataset.flowMode,w:e.clientWidth,scroll:e.scrollWidth,labelFound:!!document.getElementById(e.getAttribute('aria-labelledby'))})),
        ids:[...document.querySelectorAll('[id]')].map(e=>e.id)}));
      assert(audit.root<=width,'root overflow '+name);
      assert(audit.widgets.length===6&&audit.widgets.every(e=>e.scroll<=e.w+1&&e.labelFound),'six bounded labelled widgets '+name);
      assert(audit.math.length===781&&audit.displays===99&&audit.math.every(e=>e.w>0&&e.h>0),'all781 math laid out '+name);
      assert(new Set(audit.ids).size===audit.ids.length,'unique IDs '+name);
      checks.push({name,width,root:audit.root,math:audit.math.length,display:audit.displays,widgets:audit.widgets,uniqueIds:true});
      await shot(page.locator('.vp-doc h1'),'top-'+name);
      if(name==='desktop'){
        const sections=page.locator('.vp-doc h2');
        assert(await sections.count()===9,'nine primary headings');
        for(let i=0;i<8;i++)await shot(sections.nth(i),'desktop-section'+(i+1));
        await shot(page.locator('[data-flow-mode="solver"]'),'desktop-solver');
      }else{
        const nodes=page.locator('.vp-doc [tabindex="0"]'),scrolling=[];
        for(let i=0;i<await nodes.count();i++){
          const e=nodes.nth(i);if(!await e.isVisible())continue;
          const dim=await e.evaluate(e=>({w:e.clientWidth,scroll:e.scrollWidth,role:e.getAttribute('role'),tag:e.tagName}));
          if(dim.scroll<=dim.w+2)continue;
          await e.evaluate(e=>e.scrollLeft=0);await e.focus();await e.press('ArrowRight');await e.press('ArrowRight');await page.waitForTimeout(80);
          const moved=await e.evaluate(e=>e.scrollLeft);assert(moved>0,'keyboard horizontal scroll '+i);scrolling.push({index:i,...dim,moved});
          await e.evaluate(e=>e.scrollLeft=0);
        }
        assert(scrolling.length>0,'narrow scroll checks');checks.push({mobileKeyboardHorizontal:scrolling});
        for(const mode of ['path','average','convert','coupling','solver','denominator'])await shot(page.locator('[data-flow-mode="'+mode+'"]'),'mobile-'+mode);
        for(let i=0;i<6;i++)await shot(answers.nth(i),'mobile-answer'+(i+1));
      }
    }
    await page.setViewportSize({width:1440,height:1000});await page.getByRole('switch',{name:'切换为深色',exact:true}).click();
    assert(await page.locator('html').evaluate(e=>e.classList.contains('dark')),'dark theme');
    await shot(page.locator('[data-flow-mode="coupling"]'),'dark-coupling');
    await page.getByRole('switch',{name:'切换为浅色',exact:true}).click();checks.push({darkSwitch:true});
    assert(Object.values(page.formalFlowQA).every(a=>a.length===0),'runtime diagnostics');
    return {passed:true,checks,shots,diagnostics:page.formalFlowQA,scope:'full integrated page dimensions, formula rendering and answer expansion; viewport images still need visual inspection'};
  }catch(error){return {passed:false,error:String(error),checks,shots,diagnostics:page.formalFlowQA}}
}
