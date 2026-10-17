async page => {
  const checks=[],shots=[],assert=(ok,msg)=>{if(!ok)throw Error(msg)};
  const modes=['sampling','alignment','layout','budget','denominator','metrics','training'];
  async function shot(mode,device,bottom=false){
    const el=page.locator('[data-video-mode="'+mode+'"]');
    await el.evaluate((e,b)=>{const r=e.getBoundingClientRect();scrollTo(0,scrollY+(b?r.bottom-innerHeight+50:r.top-90))},bottom);
    await page.waitForTimeout(120);
    const path='output/playwright/video1611/'+device+'-'+mode+(bottom?'-bottom':'')+'.png';
    await page.screenshot({path,fullPage:false});shots.push(path);
  }
  try{
    for(const [device,width,height] of [['desktop',1440,1000],['mobile',390,844]]){
      await page.setViewportSize({width,height});
      const audit=await page.evaluate(()=>({width:innerWidth,root:document.documentElement.scrollWidth,
        widgets:[...document.querySelectorAll('[data-video-mode]')].map(e=>({mode:e.dataset.videoMode,client:e.clientWidth,scroll:e.scrollWidth,label:e.getAttribute('aria-labelledby'),labelFound:!!document.getElementById(e.getAttribute('aria-labelledby'))})),
        math:[...document.querySelectorAll('.vp-doc .katex')].map(e=>({w:e.getBoundingClientRect().width,h:e.getBoundingClientRect().height})),
        display:document.querySelectorAll('.vp-doc .katex-display').length,
        ids:[...document.querySelectorAll('[id]')].map(e=>e.id)}));
      assert(audit.root<=width,'root overflow '+device);assert(audit.widgets.every(w=>w.labelFound&&w.scroll<=w.client+1),'widget overflow '+device);
      assert(audit.math.length===291&&audit.display===73&&audit.math.every(m=>m.w>0&&m.h>0),'visible math '+device);
      assert(new Set(audit.ids).size===audit.ids.length,'unique ids '+device);
      checks.push({device,width,root:audit.root,widgets:audit.widgets,math:audit.math.length,display:audit.display,uniqueIds:true});
      for(const mode of modes)await shot(mode,device);
      await shot('sampling',device,true);await shot('metrics',device,true);await shot('training',device,true);
      if(device==='mobile'){
        const nodes=page.locator('.vp-doc [tabindex="0"]');let moved=0;
        for(let i=0;i<await nodes.count();i++){
          const e=nodes.nth(i);if(!await e.isVisible())continue;
          const size=await e.evaluate(e=>({client:e.clientWidth,scroll:e.scrollWidth}));if(size.scroll<=size.client+2)continue;
          await e.evaluate(e=>{e.scrollLeft=0});await e.focus();for(let k=0;k<4;k++)await e.press('ArrowRight');await page.waitForTimeout(150);
          const after=await e.evaluate(e=>e.scrollLeft);assert(after>0,'keyboard horizontal scroll '+i);
          moved++;checks.push({keyboardHorizontal:i,client:size.client,scroll:size.scroll,after});
        }
        assert(moved>0,'overflow contents exercised');
      }
    }
    await page.setViewportSize({width:1440,height:1000});
    await page.getByRole('switch',{name:'切换为深色',exact:true}).click();
    assert(await page.locator('html').evaluate(e=>e.classList.contains('dark')),'dark applied');await shot('sampling','dark');await shot('layout','dark');
    await page.getByRole('switch',{name:'切换为浅色',exact:true}).click();
    await page.emulateMedia({reducedMotion:'reduce'});
    const transition=await page.locator('[data-video-mode="sampling"] button').first().evaluate(e=>getComputedStyle(e).transitionDuration);
    assert(transition==='0s','reduced motion');checks.push({reducedMotion:transition});
    return {passed:true,checks,shots,diagnostics:page.videoQA};
  }catch(error){return {passed:false,error:String(error),checks,shots,diagnostics:page.videoQA}}
}
