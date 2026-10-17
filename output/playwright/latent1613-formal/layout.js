async page => {
  const checks=[],shots=[],assert=(ok,m)=>{if(!ok)throw Error(m)};
  async function shot(locator,name,bottom=false){
    await locator.evaluate((e,b)=>{const r=e.getBoundingClientRect();scrollTo(0,scrollY+(b?r.bottom-innerHeight+45:r.top-90))},bottom);
    await page.waitForTimeout(100);
    const path='output/playwright/latent1613-formal/'+name+'.png';await page.screenshot({path,fullPage:false});shots.push(path);
  }
  try {
    const answers=page.locator('summary').filter({hasText:'展开完整解答'});
    assert(await answers.count()===6,'six worked answers');
    for(let i=0;i<6;i++)await answers.nth(i).click();
    assert(await answers.evaluateAll(es=>es.every(e=>e.parentElement.open)),'all answer panels open');checks.push({sixAnswersOpened:true});
    for(const [name,width,height] of [['desktop',1440,1000],['mobile',390,844]]){
      await page.setViewportSize({width,height});await page.waitForTimeout(200);
      const audit=await page.evaluate(()=>({viewport:innerWidth,root:document.documentElement.scrollWidth,
        math:[...document.querySelectorAll('.vp-doc .katex')].map(e=>({w:e.getBoundingClientRect().width,h:e.getBoundingClientRect().height})),
        displays:document.querySelectorAll('.vp-doc .katex-display').length,
        widgets:[...document.querySelectorAll('[data-latent-mode]')].map(e=>({mode:e.dataset.latentMode,w:e.clientWidth,scroll:e.scrollWidth,labelFound:!!document.getElementById(e.getAttribute('aria-labelledby'))})),
        ids:[...document.querySelectorAll('[id]')].map(e=>e.id)}));
      assert(audit.root<=width,'root overflow '+name);
      assert(audit.widgets.length===6&&audit.widgets.every(e=>e.scroll<=e.w+1&&e.labelFound),'six widgets bounded '+name);
      assert(audit.math.length===768&&audit.displays===154&&audit.math.every(e=>e.w>0&&e.h>0),'all math laid out '+name);
      assert(new Set(audit.ids).size===audit.ids.length,'unique element ids '+name);
      checks.push({name,width,root:audit.root,math:audit.math.length,display:audit.displays,widgets:audit.widgets,uniqueIds:true});
      await shot(page.locator('.vp-doc h1'),'top-'+name);
      for(const mode of (name==='desktop'?['size','attention','guidance']:['collision','scale','attention','guidance','cost']))await shot(page.locator('[data-latent-mode="'+mode+'"]'),name+'-'+mode);
      if(name==='mobile'){
        const nodes=page.locator('.vp-doc [tabindex="0"]');const scrolling=[];
        for(let i=0;i<await nodes.count();i++){
          const e=nodes.nth(i);if(!await e.isVisible())continue;
          const dim=await e.evaluate(e=>({w:e.clientWidth,scroll:e.scrollWidth,role:e.getAttribute('role'),tag:e.tagName}));
          if(dim.scroll<=dim.w+2)continue;
          await e.evaluate(e=>{e.scrollLeft=0});await e.focus();await e.press('ArrowRight');await e.press('ArrowRight');await page.waitForTimeout(100);
          const x=await e.evaluate(e=>e.scrollLeft);assert(x>0,'keyboard horizontal movement '+i);scrolling.push({index:i,...dim,moved:x});
          await e.evaluate(e=>{e.scrollLeft=0});
        }
        assert(scrolling.length>0,'narrow scroll checks');checks.push({mobileKeyboardHorizontal:scrolling});
        const formula=page.locator('.vp-doc .katex-display').filter({hasText:'softmax'}).last();await shot(formula,'mobile-attention-formula');
        for(let k=0;k<6;k++)await shot(answers.nth(k),'mobile-answer'+(k+1));
      }
    }
    await page.setViewportSize({width:1440,height:1000});await page.getByRole('switch',{name:'切换为深色',exact:true}).click();
    assert(await page.locator('html').evaluate(e=>e.classList.contains('dark')),'dark state');
    await shot(page.locator('[data-latent-mode="cost"]'),'dark-cost');
    await page.getByRole('switch',{name:'切换为浅色',exact:true}).click();checks.push({darkSwitch:true});
    assert(Object.values(page.formalLatentQA).every(a=>a.length===0),'diagnostics');
    return {passed:true,checks,shots,diagnostics:page.formalLatentQA};
  }catch(error){return {passed:false,error:String(error),checks,shots,diagnostics:page.formalLatentQA}}
}
