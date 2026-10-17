async page => {
  const checks=[],shots=[],w=m=>page.locator('[data-generation-mode="'+m+'"]');
  const assert=(ok,msg)=>{if(!ok)throw Error(msg)};
  const save=async(mode,name,element=true,extra=0)=>{
    const e=w(mode);await e.evaluate(e=>e.scrollIntoView({block:'start',behavior:'instant'}));
    await page.evaluate(y=>window.scrollBy(0,y),-110+extra);await page.waitForTimeout(120);
    const path='output/playwright/speech1610/'+name+'.png';
    if(element)await e.screenshot({path});else await page.screenshot({path,fullPage:false});
    shots.push({path,mode,viewport:page.viewportSize(),box:await e.boundingBox()});
  };
  const layout=async label=>{
    const r=await page.evaluate(()=>({width:innerWidth,root:document.documentElement.scrollWidth,
      math:document.querySelectorAll('.vp-doc .katex').length,display:document.querySelectorAll('.vp-doc .katex-display').length,
      badMath:[...document.querySelectorAll('.vp-doc .katex')].filter(e=>e.getBoundingClientRect().width<=0||e.getBoundingClientRect().height<=0).length,
      widgets:[...document.querySelectorAll('.generation-lab')].map(e=>({mode:e.dataset.generationMode,client:e.clientWidth,scroll:e.scrollWidth}))}));
    assert(r.root<=r.width&&r.math===476&&r.display===106&&!r.badMath&&!r.widgets.some(w=>w.scroll>w.client+1),label+JSON.stringify(r));
    checks.push({layout:label,...r});
  };
  try{
    const answers=page.locator('.vp-doc summary').filter({hasText:/^展开完整解答$/});
    assert(await answers.count()===6,'answers');
    for(let i=0;i<6;i++){if(await answers.nth(i).locator('..').getAttribute('open')===null)await answers.nth(i).click();}
    const eventSummary=w('cancel').locator('details:not(.raw-record)>summary');
    if(await eventSummary.locator('..').getAttribute('open')!==null)await eventSummary.click();
    await layout('desktop1440x1000 answers open');
    await save('condition','desktop-context',false);
    for(const mode of ['condition','history','duration','codec','playback','cancel','quality','training'])await save(mode,'desktop-'+mode);
    await page.getByRole('switch',{name:'切换为深色',exact:true}).click();await save('codec','desktop-codec-dark');
    await page.getByRole('switch',{name:'切换为浅色',exact:true}).click();
    await page.setViewportSize({width:390,height:844});await layout('mobile390x844 answers open');
    await save('condition','mobile-condition',false);
    for(const mode of ['duration','codec','playback','quality','training']){
      await save(mode,'mobile-'+mode+'-top',false);
      await save(mode,'mobile-'+mode+'-bottom',false,Math.max(0,(await w(mode).boundingBox()).height-640));
    }
    const formulaOverflow=await page.locator('.vp-doc .katex-display').evaluateAll(es=>es.map((e,i)=>({i,width:e.clientWidth,scroll:e.scrollWidth,tab:e.tabIndex})).filter(x=>x.scroll>x.width+2));
    for(const x of formulaOverflow){
      const e=page.locator('.vp-doc .katex-display').nth(x.i);assert(x.tab===0,'formula tabindex');
      await e.focus();await e.press('ArrowRight');await page.waitForTimeout(120);
      const moved=await e.evaluate(e=>e.scrollLeft);assert(moved>0,'formula scroll '+x.i);
      checks.push({formulaScroll:x.i,moved});
    }
    for(const mode of ['history','duration','codec','playback','cancel','quality','training']){
      const tables=w(mode).locator('.scroll-table');
      for(let i=0;i<await tables.count();i++){
        const e=tables.nth(i);if(!await e.isVisible())continue;
        if(!await e.evaluate(e=>e.scrollWidth>e.clientWidth+2))continue;
        await e.focus();await e.press('ArrowRight');await page.waitForTimeout(120);
        const moved=await e.evaluate(e=>e.scrollLeft);assert(moved>0,'table scroll '+mode);
        checks.push({tableScroll:mode,index:i,moved});
      }
    }
    page.speechQA.checks.push(...checks);page.speechQA.screenshots.push(...shots);
    return{passed:true,answersOpened:6,checks,screenshots:shots,diagnostics:{errors:page.speechQA.errors,warnings:page.speechQA.warnings,badResponses:page.speechQA.badResponses}};
  }catch(error){page.speechQA.checks.push(...checks);page.speechQA.screenshots.push(...shots);return{passed:false,error:String(error),checks,screenshots:shots}}
}
