async page => {
  const checks=[],screenshots=[],labels=[],modes=['path','coupling','solver'];
  const w=m=>page.locator('[data-flow-mode="'+m+'"]'),assert=(v,m)=>{if(!v)throw Error(m)};
  let style;
  const measure=async(theme,mode)=>{
    const rows=await w(mode).locator('svg text').evaluateAll(nodes=>nodes.map(e=>{const b=e.getBBox(),svg=e.ownerSVGElement,ratio=svg.getBoundingClientRect().width/510;return {text:e.textContent,x:b.x,y:b.y,w:b.width,h:b.height,font:parseFloat(getComputedStyle(e).fontSize),effectiveFont:parseFloat(getComputedStyle(e).fontSize)*ratio}}));
    assert(rows.every(r=>r.font===24&&r.effectiveFont>=14&&r.x>=0&&r.y>=0&&r.x+r.w<=510&&r.y+r.h<=260),'readable contained labels '+theme+' '+mode);
    labels.push({theme,mode,rows});checks.push('readable contained SVG text '+theme+' '+mode);
  };
  try{
    await page.setViewportSize({width:390,height:3800});
    await page.waitForFunction(()=>getComputedStyle(document.querySelector('.flow-lab svg text')).fontSize==='24px');
    style=await page.addStyleTag({content:'.VPNav{visibility:hidden!important}'});
    for(const mode of modes){
      await measure('light',mode);const file='v2-mobile-'+mode+'.png';await w(mode).screenshot({path:'output/playwright/flow1615/'+file,scale:'css'});screenshots.push(file);
    }
    await style.evaluate(e=>e.remove());style=null;await page.setViewportSize({width:390,height:844});
    await w('path').scrollIntoViewIfNeeded();await page.screenshot({path:'output/playwright/flow1615/mobile-viewport-v2.png',scale:'css'});screenshots.push('mobile-viewport-v2.png');
    await page.setViewportSize({width:1440,height:1000});await page.getByRole('switch',{name:'Switch to dark theme',exact:true}).click();
    await page.setViewportSize({width:390,height:3800});style=await page.addStyleTag({content:'.VPNav{visibility:hidden!important}'});
    await measure('dark','solver');await w('solver').screenshot({path:'output/playwright/flow1615/v2-dark-390-solver.png',scale:'css'});screenshots.push('v2-dark-390-solver.png');
    await style.evaluate(e=>e.remove());style=null;await page.setViewportSize({width:1440,height:1000});
    await page.getByRole('switch',{name:'Switch to light theme',exact:true}).click();
    const root=await page.evaluate(()=>({width:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth}));assert(root.width===root.scroll,'root no overflow');
    assert(!page.flowQA.errors.length&&!page.flowQA.warnings.length&&!page.flowQA.failed.length,'runtime diagnostics');
    return {passed:true,checks,labels,screenshots,diagnostics:page.flowQA,scope:'targeted mobile font correction only; previous controls and numeric tests not rerun'};
  }catch(error){return {passed:false,checks,error:String(error),labels,screenshots,diagnostics:page.flowQA}}
  finally{if(style)await style.evaluate(e=>e.remove())}
}
