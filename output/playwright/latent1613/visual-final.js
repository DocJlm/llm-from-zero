async page => {
  const checks=[],screenshots=[],layouts=[],scrolls=[],modes=['size','collision','scale','attention','guidance','cost'];
  const assert=(ok,message)=>{if(!ok)throw Error(message)},w=m=>page.locator('[data-latent-mode="'+m+'"]');
  try {
    for(const viewport of [{width:1440,height:1000},{width:390,height:844}]){
      await page.setViewportSize(viewport);
      const geometry=await page.evaluate(()=>({viewport:[innerWidth,innerHeight],client:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth,
        components:[...document.querySelectorAll('[data-latent-mode]')].map(e=>({mode:e.dataset.latentMode,left:e.getBoundingClientRect().left,right:e.getBoundingClientRect().right,client:e.clientWidth,scroll:e.scrollWidth}))}));
      assert(geometry.scroll<=geometry.client,'root overflow '+viewport.width);
      for(const c of geometry.components)assert(c.scroll<=c.client&&c.left>=0&&c.right<=viewport.width,'component overflow '+c.mode);
      layouts.push(geometry);checks.push('no root/component overflow '+viewport.width);
      if(viewport.width===390){
        await w('size').scrollIntoViewIfNeeded();await page.screenshot({path:'output/playwright/latent1613/mobile-viewport-final.png',scale:'css'});screenshots.push('mobile-viewport-final.png');
        for(const m of ['size','attention','cost']){
          const scroller=w(m).locator('.scroll'), before=await scroller.evaluate(e=>({left:e.scrollLeft,max:e.scrollWidth-e.clientWidth}));
          if(before.max>0){await scroller.focus();for(let i=0;i<6;i++)await scroller.press('ArrowRight');await page.waitForTimeout(250);const after=await scroller.evaluate(e=>e.scrollLeft);assert(after>before.left,'keyboard horizontal scroll '+m);scrolls.push({mode:m,before,after});}
        }
        const slider=w('guidance').getByRole('slider',{name:/混合强度/});await slider.focus();await slider.press('Home');await slider.press('ArrowRight');
        assert(Number(await slider.inputValue())===.25,'keyboard range');
        const outline=await slider.evaluate(e=>getComputedStyle(e).outlineStyle);assert(outline!=='none','visible focus');
        await w('guidance').getByRole('button',{name:'恢复本例',exact:true}).click();checks.push('mobile keyboard and scroll');
      }
    }
    // Tall capture viewport prevents screenshot resizing. Hide fixture navigation only while capturing.
    await page.addStyleTag({content:'.VPNav{visibility:hidden!important}'});
    for(const view of [{name:'desktop',width:1440,height:2400},{name:'mobile',width:390,height:3600}]){
      await page.setViewportSize({width:view.width,height:view.height});
      for(const m of modes){
        await w(m).getByRole('button',{name:'恢复本例',exact:true}).click();
        for(const scroller of await w(m).locator('.scroll').all())await scroller.evaluate(e=>e.scrollLeft=0);
        const path=`output/playwright/latent1613/final-${view.name}-${m}.png`;
        await w(m).screenshot({path,scale:'css'});screenshots.push(`final-${view.name}-${m}.png`);
      }
    }
    // Exercise the site's real appearance switch; navigation hidden only by capture stylesheet.
    await page.evaluate(()=>{document.querySelectorAll('style').forEach(e=>{if(e.textContent==='.VPNav{visibility:hidden!important}')e.remove()})});
    await page.setViewportSize({width:1440,height:1000});
    await page.getByRole('switch',{name:'Switch to dark theme'}).click();
    assert(await page.locator('html').evaluate(e=>e.classList.contains('dark')),'dark UI toggle');
    await page.addStyleTag({content:'.VPNav{visibility:hidden!important}'});
    const darkInk=await w('guidance').evaluate(e=>getComputedStyle(e).getPropertyValue('--warm').trim());assert(darkInk==='#e4b377','scoped dark accent');
    for(const view of [{name:'dark-desktop',width:1440,height:2400},{name:'dark-mobile',width:390,height:3600}]){
      await page.setViewportSize({width:view.width,height:view.height});
      const m=view.width===1440?'guidance':'cost',path=`output/playwright/latent1613/final-${view.name}-${m}.png`;
      await w(m).screenshot({path,scale:'css'});screenshots.push(`final-${view.name}-${m}.png`);
    }
    checks.push('light/dark six-mode captures and dark accent');
    await page.evaluate(()=>{document.querySelectorAll('style').forEach(e=>{if(e.textContent==='.VPNav{visibility:hidden!important}')e.remove()})});
    await page.setViewportSize({width:1440,height:1000});await page.getByRole('switch',{name:'Switch to light theme'}).click();
    assert(!page.latentQA.errors.length&&!page.latentQA.warnings.length&&!page.latentQA.failed.length,'runtime diagnostics');
    return {passed:true,checks,layouts,scrolls,screenshots,dark_accent:darkInk,diagnostics:page.latentQA,
      screenshot_method:'Full components in tall viewport; fixture navbar hidden only for full-component captures. Separate 390x844 unmodified viewport screenshot retained.'};
  }catch(error){return {passed:false,checks,layouts,scrolls,screenshots,error:String(error),diagnostics:page.latentQA};}
}
