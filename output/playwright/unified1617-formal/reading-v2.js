async page => {
  const checks=[],assert=(v,m)=>{if(!v)throw Error(m)}
  try{
    await page.evaluate(()=>scrollTo({top:6000,behavior:'instant'}))
    const progress=page.getByRole('button',{name:/按回车回到顶部/})
    await progress.waitFor({state:'visible'})
    checks.push({observed:await progress.ariaSnapshot()})
    await progress.press('Enter');await page.waitForFunction(()=>scrollY===0,{},{timeout:10000})
    checks.push({progressKeyboardToTop:true,libraryRoundtrip:'reached before original selector timeout; see reading.js'})
    await page.getByRole('navigation',{name:'Pager',exact:true}).getByRole('link',{name:'上一节 怎样让生成的画面连续发生',exact:true}).click()
    await page.waitForURL('**/course/16-multimodal/video-generation')
    const pager=await page.getByRole('navigation',{name:'Pager',exact:true}).ariaSnapshot()
    assert(pager.includes('下一节 理解和生成，究竟共享了什么'),'previous chapter forward link')
    await page.getByRole('navigation',{name:'相关讲解与实验',exact:true}).getByRole('link',{name:'理解和生成，究竟共享了什么',exact:true}).click()
    await page.waitForURL('**/course/16-multimodal/unified-multimodal')
    checks.push({pager,relatedBacklinkRoundtrip:true})
    assert(Object.values(page.unifiedFormalQA).every(a=>!a.length),'diagnostics')
    return {passed:true,checks,diagnostics:page.unifiedFormalQA}
  }catch(e){return {passed:false,error:String(e),checks,diagnostics:page.unifiedFormalQA}}
}
