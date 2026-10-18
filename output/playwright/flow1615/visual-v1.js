async page => {
  const checks=[],layouts=[],screenshots=[],scrolls=[],contrasts=[],modes=['path','average','convert','coupling','solver','denominator'];
  const w=m=>page.locator('[data-flow-mode="'+m+'"]'),assert=(ok,m)=>{if(!ok)throw Error(m)};
  const layout=async name=>{
    const data=await page.evaluate(()=>({viewport:[innerWidth,innerHeight],client:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth,
      components:[...document.querySelectorAll('[data-flow-mode]')].map(e=>({mode:e.dataset.flowMode,left:e.getBoundingClientRect().left,right:e.getBoundingClientRect().right,client:e.clientWidth,scroll:e.scrollWidth}))}));
    layouts.push({name,...data});assert(data.scroll<=data.client,'root overflow '+name);
    for(const c of data.components)assert(c.scroll<=c.client&&c.left>=0&&c.right<=data.viewport[0],'component overflow '+name+' '+c.mode);
    checks.push('no root/component overflow '+name);
  };
  const palette=async theme=>{
    const rows=await page.evaluate(()=>{
      const rgb=s=>s.match(/[\d.]+/g).slice(0,3).map(Number),lum=a=>a.map(v=>{v/=255;return v<=.04045?v/12.92:((v+.055)/1.055)**2.4}).reduce((s,v,i)=>s+v*[.2126,.7152,.0722][i],0);
      return ['.flow-lab .eyebrow','.flow-lab .stats strong'].map(selector=>{const e=document.querySelector(selector),fg=getComputedStyle(e).color,bg=getComputedStyle(e.closest('.flow-lab')).backgroundColor,a=lum(rgb(fg)),b=lum(rgb(bg));return {selector,fg,bg,ratio:(Math.max(a,b)+.05)/(Math.min(a,b)+.05)}})
    });contrasts.push({theme,rows});assert(rows.every(r=>r.ratio>=4.5),'specified text contrast '+theme);checks.push('specified text contrast '+theme);
  };
  let style;
  try{
    for(const size of [{width:1440,height:1000},{width:390,height:844}]){
      await page.setViewportSize(size);await layout(String(size.width));
      for(const m of ['path','coupling','solver']){
        const labels=await w(m).locator('svg text').evaluateAll(nodes=>nodes.map(e=>{const r=e.getBBox();return {x:r.x,y:r.y,w:r.width,h:r.height}}));
        assert(labels.every(b=>b.x>=0&&b.y>=0&&b.x+b.w<=510&&b.y+b.h<=260),'plot labels inside viewBox '+m);
      }
      checks.push('plot labels contained '+size.width);
      if(size.width===390){
        await w('path').scrollIntoViewIfNeeded();await page.screenshot({path:'output/playwright/flow1615/mobile-viewport-v1.png',scale:'css'});screenshots.push('mobile-viewport-v1.png');
        for(const m of ['path','solver']){
          const area=w(m).locator('.scroll'),before=await area.evaluate(e=>({left:e.scrollLeft,max:e.scrollWidth-e.clientWidth}));
          if(before.max>0){await area.focus();for(let i=0;i<6;i++)await area.press('ArrowRight');await page.waitForTimeout(180);const after=await area.evaluate(e=>e.scrollLeft);assert(after>before.left,'keyboard scroll '+m);scrolls.push({mode:m,before,after});await area.evaluate(e=>e.scrollLeft=0)}
        }
        const slider=w('path').getByRole('slider',{name:/读者时钟/});await slider.focus();await slider.press('Home');await slider.press('ArrowRight');
        assert(Number(await slider.inputValue())===.01,'mobile range keyboard');assert((await slider.evaluate(e=>getComputedStyle(e).outlineStyle))!=='none','focus visible');
        await w('path').getByRole('button',{name:'复位本例',exact:true}).click();checks.push('mobile tables and range keyboard');
      }
    }
    await palette('light');
    style=await page.addStyleTag({content:'.VPNav{visibility:hidden!important}'});
    for(const size of [{name:'desktop',width:1440,height:2600},{name:'mobile',width:390,height:3800}]){
      await page.setViewportSize(size);
      for(const m of modes){
        await w(m).getByRole('button',{name:'复位本例',exact:true}).click();
        const file='v1-'+size.name+'-'+m+'.png';await w(m).screenshot({path:'output/playwright/flow1615/'+file,scale:'css'});screenshots.push(file);
      }
    }
    await w('convert').getByRole('slider',{name:/时间 t/}).press('Home');await layout('390 singular endpoint');
    await w('convert').screenshot({path:'output/playwright/flow1615/v1-mobile-singular.png',scale:'css'});screenshots.push('v1-mobile-singular.png');
    await w('convert').getByRole('button',{name:'复位本例',exact:true}).click();
    await w('denominator').getByRole('combobox',{name:'rank数 W',exact:true}).selectOption('8');
    await w('denominator').getByRole('slider',{name:/返回有效输出/}).press('Home');await layout('390 eight ranks and zero returns');
    await w('denominator').screenshot({path:'output/playwright/flow1615/v1-mobile-zero-return.png',scale:'css'});screenshots.push('v1-mobile-zero-return.png');
    await w('denominator').getByRole('button',{name:'复位本例',exact:true}).click();
    await style.evaluate(e=>e.remove());style=null;
    await page.setViewportSize({width:1440,height:1000});await page.getByRole('switch',{name:'Switch to dark theme',exact:true}).click();
    assert(await page.locator('html').evaluate(e=>e.classList.contains('dark')),'dark theme applied');await palette('dark');
    style=await page.addStyleTag({content:'.VPNav{visibility:hidden!important}'});
    for(const [m,width,height] of [['coupling',1440,2600],['solver',390,3800]]){
      await page.setViewportSize({width,height});await layout('dark '+width);
      const file='v1-dark-'+width+'-'+m+'.png';await w(m).screenshot({path:'output/playwright/flow1615/'+file,scale:'css'});screenshots.push(file);
    }
    await style.evaluate(e=>e.remove());style=null;await page.setViewportSize({width:1440,height:1000});
    await page.getByRole('switch',{name:'Switch to light theme',exact:true}).click();
    assert(!page.flowQA.errors.length&&!page.flowQA.warnings.length&&!page.flowQA.failed.length,'runtime diagnostics');
    return {passed:true,checks,layouts,contrasts,scrolls,screenshots,diagnostics:page.flowQA,scope:'local component rendering; images still need actual visual inspection'};
  }catch(error){return {passed:false,checks,error:String(error),layouts,contrasts,scrolls,screenshots,diagnostics:page.flowQA}}
  finally{if(style)await style.evaluate(e=>e.remove())}
}
