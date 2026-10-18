async page => {
  const checks=[],assert=(v,m)=>{if(!v)throw Error(m)};
  try{
    await page.getByRole('button',{name:'收藏本篇',exact:true}).click();
    await page.getByRole('navigation',{name:'Main Navigation',exact:true}).getByRole('link',{name:'我的阅读',exact:true}).click();await page.waitForURL('**/zh-cn/reading');
    const library=page.locator('.reading-library');const observed=await library.ariaSnapshot();assert(observed.includes('收藏的文章'),'library observed');
    await library.locator('section[aria-labelledby="saved-reading"]').getByRole('link',{name:'让学习助手的图像和声音证据可以回看',exact:true}).click();await page.waitForURL('**/course/16-multimodal/multimodal-evidence-assistant');
    await page.getByRole('button',{name:'已收藏',exact:true}).click();checks.push({libraryRoundtrip:true});
    // Toolbar clicks legitimately scroll to the top. Exercise the progress control after scrolling.
    await page.evaluate(()=>scrollTo({top:6000,behavior:'instant'}));const progress=page.getByRole('button',{name:/按回车回到顶部/});await progress.waitFor({state:'visible'});await progress.press('Enter');await page.waitForFunction(()=>scrollY===0,{},{timeout:10000});checks.push({progressKeyboardToTop:true});
    await page.getByRole('navigation',{name:'Pager',exact:true}).getByRole('link',{name:'上一节 理解和生成，究竟共享了什么',exact:true}).click();await page.waitForURL('**/course/16-multimodal/unified-multimodal');
    const pager=await page.getByRole('navigation',{name:'Pager',exact:true}).ariaSnapshot();assert(pager.includes('下一节 让学习助手的图像和声音证据可以回看'),'next chapter');
    await page.getByRole('navigation',{name:'相关讲解与实验',exact:true}).getByRole('link',{name:'让学习助手的图像和声音证据可以回看',exact:true}).click();await page.waitForURL('**/course/16-multimodal/multimodal-evidence-assistant');checks.push({pager,relatedBacklink:true});
    return {passed:Object.values(page.evidenceQA).every(a=>!a.length),checks,diagnostics:page.evidenceQA};
  }catch(e){return {passed:false,error:String(e),checks,diagnostics:page.evidenceQA}}
}
