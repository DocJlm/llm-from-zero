async page => {
  const checks=[],shots=[],assert=(v,m)=>{if(!v)throw Error(m)}
  try{
    await page.getByRole('button',{name:'阅读设置',exact:true}).click()
    assert((await page.locator('#reading-preferences').ariaSnapshot()).includes('字号'),'settings observed')
    await page.setViewportSize({width:390,height:844})
    const font=page.getByRole('slider',{name:/^字号 /});await font.focus();await font.press('End')
    const size=await page.evaluate(()=>({font:getComputedStyle(document.querySelector('.vp-doc')).fontSize,width:document.documentElement.scrollWidth,viewport:innerWidth}))
    assert(size.font==='22px'&&size.width<=size.viewport,'mobile large text');checks.push({largeFont:size})
    const shot='output/playwright/evidence1618-formal/mobile-reading-settings.png';await page.screenshot({path:shot});shots.push(shot)
    await page.getByRole('button',{name:'恢复默认',exact:true}).click();await page.keyboard.press('Escape')
    await page.getByRole('button',{name:'收藏本篇',exact:true}).click()
    await page.evaluate(()=>scrollTo({top:20000,behavior:'instant'}))
    await page.waitForFunction(()=>{const b=JSON.parse(localStorage.getItem('llm0-reading-bookmark:'+location.pathname)||'null');return b&&Math.abs(scrollY-20000)<3&&Math.abs(b.scrollY-scrollY)<3})
    const before=await page.evaluate(()=>({y:scrollY,bookmark:JSON.parse(localStorage.getItem('llm0-reading-bookmark:'+location.pathname))}))
    await page.reload();await page.waitForFunction(()=>Math.abs(scrollY-20000)<4)
    const after=await page.evaluate(()=>({y:scrollY,bookmark:JSON.parse(localStorage.getItem('llm0-reading-bookmark:'+location.pathname))}))
    assert(await page.getByRole('button',{name:'已收藏',exact:true}).count()===1,'favorite survives reload')
    checks.push({bookmark:{before,after},favoritePersists:true})
    await page.setViewportSize({width:1440,height:1000})
    await page.getByRole('navigation',{name:'Main Navigation',exact:true}).getByRole('link',{name:'我的阅读',exact:true}).click()
    await page.waitForURL('**/zh-cn/reading')
    const library=page.locator('.reading-library')
    assert((await library.ariaSnapshot()).includes('收藏的文章'),'library observed')
    const favorite=library.locator('section[aria-labelledby="saved-reading"]').getByRole('link',{name:'让学习助手的图像和声音证据可以回看',exact:true})
    assert(await favorite.count()===1,'favorite represented in library')
    await favorite.click();await page.waitForURL('**/course/16-multimodal/multimodal-evidence-assistant')
    await page.getByRole('button',{name:'已收藏',exact:true}).click()
    await page.getByRole('button',{name:/按回车回到顶部/}).press('Enter');await page.waitForFunction(()=>scrollY===0)
    checks.push({libraryRoundtrip:true,progressKeyboardToTop:true})
    assert(Object.values(page.evidenceQA).every(a=>!a.length),'diagnostics');return {passed:true,checks,shots,diagnostics:page.evidenceQA}
  }catch(e){return {passed:false,error:String(e),checks,shots,diagnostics:page.evidenceQA}}
}
