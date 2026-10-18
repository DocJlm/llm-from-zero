async page => {
  const checks=[],screenshots=[],layouts=[],scrolls=[],contrasts=[],modes=['patch','attention','modulation','gradient','budget','guidance'];
  const w=m=>page.locator('[data-dit-mode="'+m+'"]'),assert=(ok,message)=>{if(!ok)throw Error(message)};
  const layout=()=>page.evaluate(()=>({viewport:[innerWidth,innerHeight],client:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth,
    components:[...document.querySelectorAll('[data-dit-mode]')].map(e=>({mode:e.dataset.ditMode,left:e.getBoundingClientRect().left,right:e.getBoundingClientRect().right,client:e.clientWidth,scroll:e.scrollWidth}))}));
  const checkLayout=async name=>{const g=await layout();assert(g.scroll<=g.client,'root overflow '+name);for(const c of g.components)assert(c.scroll<=c.client&&c.left>=0&&c.right<=g.viewport[0],'component overflow '+name+' '+c.mode);layouts.push({name,...g});checks.push('no root/component overflow '+name)};
  const palette=()=>page.evaluate(()=>{
    const rgb=s=>s.match(/[\d.]+/g).slice(0,3).map(Number),luma=a=>a.map(v=>{v/=255;return v<=.04045?v/12.92:((v+.055)/1.055)**2.4}).reduce((s,v,i)=>s+v*[.2126,.7152,.0722][i],0);
    return ['.dit-lab .matrix .selected','.dit-lab .eyebrow'].map(selector=>{const e=document.querySelector(selector),c=getComputedStyle(e),bg=getComputedStyle(selector.includes('eyebrow')?e.closest('.dit-lab'):e).backgroundColor;const a=luma(rgb(c.color)),b=luma(rgb(bg));return {selector,foreground:c.color,background:bg,ratio:(Math.max(a,b)+.05)/(Math.min(a,b)+.05)}})
  });
  let captureStyle;
  try {
    await page.reload();await w('patch').waitFor();
    for(const viewport of [{width:1440,height:1000},{width:390,height:844}]){
      await page.setViewportSize(viewport);await checkLayout(String(viewport.width));
      const labels=await w('attention').locator('.slot-label').evaluateAll(nodes=>nodes.map(e=>{const b=e.getBBox();return {x:b.x,y:b.y,w:b.width,h:b.height}}));assert(labels.every(b=>b.x>=0&&b.x+b.w<=420&&b.y>=0&&b.y+b.h<=220&&(b.x+b.w<47||b.x>373)),'slot labels outside edges and rings');
      assert(await w('budget').locator('.budget-table td').evaluateAll(nodes=>nodes.every(e=>e.scrollWidth<=e.clientWidth)),'budget results fit cells');checks.push('slot labels and wrapped budget '+viewport.width);
      if(viewport.width===390){
        await w('patch').scrollIntoViewIfNeeded();await page.screenshot({path:'output/playwright/dit1614/mobile-viewport-final.png',scale:'css'});screenshots.push('mobile-viewport-final.png');
        for(const m of ['attention','modulation','gradient','budget','guidance']){
          const scroller=w(m).locator('.scroll').first(),before=await scroller.evaluate(e=>({left:e.scrollLeft,max:e.scrollWidth-e.clientWidth}));
          if(before.max>0){await scroller.focus();for(let i=0;i<6;i++)await scroller.press('ArrowRight');await page.waitForTimeout(200);const after=await scroller.evaluate(e=>e.scrollLeft);assert(after>before.left,'keyboard scroll '+m);scrolls.push({mode:m,before,after})}
        }
        const slider=w('attention').getByRole('slider',{name:/Q倍率/});await slider.focus();await slider.press('Home');await slider.press('ArrowRight');assert(Number(await slider.inputValue())===.5,'keyboard range step');assert((await slider.evaluate(e=>getComputedStyle(e).outlineStyle))!=='none','focus outline');checks.push('mobile table and slider keyboard');
        await w('attention').getByRole('button',{name:'复位本例',exact:true}).click();
      }
    }
    const light=await palette();assert(light.every(x=>x.ratio>=4.5),'light selected-cell and eyebrow contrast');contrasts.push({theme:'light',samples:light});checks.push('specified light text contrasts');
    // Full component captures use the same width with a taller viewport; fixture nav is hidden only during captures.
    captureStyle=await page.addStyleTag({content:'.VPNav{visibility:hidden!important}'});
    for(const viewport of [{name:'desktop',width:1440,height:2600},{name:'mobile',width:390,height:3800}]){
      await page.setViewportSize({width:viewport.width,height:viewport.height});
      for(const m of modes){
        await w(m).getByRole('button',{name:'复位本例',exact:true}).click();
        for(const s of await w(m).locator('.scroll').all())await s.evaluate(e=>e.scrollLeft=0);
        const name='final-'+viewport.name+'-'+m+'.png';await w(m).screenshot({path:'output/playwright/dit1614/'+name,scale:'css'});screenshots.push(name);
      }
    }
    await w('patch').getByRole('combobox',{name:'patch边长',exact:true}).selectOption('4');await w('patch').getByRole('combobox',{name:'查看通道',exact:true}).selectOption('1');await w('patch').getByRole('checkbox').check();
    await w('guidance').getByRole('combobox',{name:'请求图数',exact:true}).selectOption('50000');await w('guidance').getByRole('combobox',{name:'每进程批量',exact:true}).selectOption('16');await w('guidance').getByRole('combobox',{name:'采样更新次数',exact:true}).selectOption('1000');await w('guidance').getByRole('slider',{name:/CFG强度/}).press('End');
    await checkLayout('390 extreme inputs');
    for(const m of ['patch','guidance']){const name='final-mobile-extreme-'+m+'.png';await w(m).screenshot({path:'output/playwright/dit1614/'+name,scale:'css'});screenshots.push(name);await w(m).getByRole('button',{name:'复位本例',exact:true}).click()}
    await captureStyle.evaluate(e=>e.remove());captureStyle=null;
    await page.setViewportSize({width:1440,height:1000});await page.getByRole('switch',{name:'Switch to dark theme',exact:true}).click();assert(await page.locator('html').evaluate(e=>e.classList.contains('dark')),'dark switch');
    const dark=await palette();assert(dark.every(x=>x.ratio>=4.5),'dark selected-cell and eyebrow contrast');contrasts.push({theme:'dark',samples:dark});checks.push('specified dark text contrasts');
    captureStyle=await page.addStyleTag({content:'.VPNav{visibility:hidden!important}'});
    for(const [m,width,height] of [['attention',1440,2600],['guidance',390,3800]]){
      await page.setViewportSize({width,height});await checkLayout('dark '+width);
      const name='final-dark-'+width+'-'+m+'.png';await w(m).screenshot({path:'output/playwright/dit1614/'+name,scale:'css'});screenshots.push(name);
    }
    await captureStyle.evaluate(e=>e.remove());captureStyle=null;
    await page.setViewportSize({width:1440,height:1000});await page.getByRole('switch',{name:'Switch to light theme',exact:true}).click();
    await page.setViewportSize({width:1440,height:1000});
    assert(!page.ditQA.errors.length&&!page.ditQA.warnings.length&&!page.ditQA.failed.length,'runtime diagnostics');
    return {passed:true,checks,layouts,scrolls,contrasts,screenshots,diagnostics:page.ditQA,scope:'isolated component layout and controls; screenshots still require human visual inspection'};
  }catch(error){return {passed:false,checks,error:String(error),layouts,scrolls,contrasts,screenshots,diagnostics:page.ditQA}}
  finally{if(captureStyle)await captureStyle.evaluate(e=>e.remove())}
}
