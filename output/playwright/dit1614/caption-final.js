async page => {
  const screenshots=[],checks=[];let hide;
  const w=page.locator('[data-dit-mode="attention"]'),assert=(ok,message)=>{if(!ok)throw Error(message)};
  try {
    await page.setViewportSize({width:1440,height:2600});await page.reload();await w.waitFor();
    assert((await w.locator('.legend').textContent()).includes('圆旁是当前槽位'),'caption describes side labels');checks.push('caption matches diagram');
    hide=await page.addStyleTag({content:'.VPNav{visibility:hidden!important}'});
    for(const [name,width,height] of [['accepted-desktop-attention.png',1440,2600],['accepted-mobile-attention.png',390,3800]]){
      await page.setViewportSize({width,height});assert(await w.evaluate(e=>e.scrollWidth<=e.clientWidth),'no local overflow');
      await w.screenshot({path:'output/playwright/dit1614/'+name,scale:'css'});screenshots.push(name);
    }
    await hide.evaluate(e=>e.remove());hide=null;
    await page.setViewportSize({width:1440,height:2600});await page.getByRole('switch',{name:'Switch to dark theme',exact:true}).click();
    hide=await page.addStyleTag({content:'.VPNav{visibility:hidden!important}'});
    await w.screenshot({path:'output/playwright/dit1614/accepted-dark-attention.png',scale:'css'});screenshots.push('accepted-dark-attention.png');
    await hide.evaluate(e=>e.remove());hide=null;
    await page.getByRole('switch',{name:'Switch to light theme',exact:true}).click();await page.setViewportSize({width:1440,height:1000});checks.push('three corrected-caption captures');
    assert(!page.ditQA.errors.length&&!page.ditQA.warnings.length&&!page.ditQA.failed.length,'runtime diagnostics');
    return {passed:true,checks,screenshots,diagnostics:page.ditQA,scope:'caption-only followup; previous numeric and controls results not rerun'};
  }catch(error){return {passed:false,checks,screenshots,error:String(error)}}
  finally{if(hide)await hide.evaluate(e=>e.remove())}
}
