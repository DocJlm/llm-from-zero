async page => {
  const checks=[],shots=[],assert=(v,m)=>{if(!v)throw Error(m)}
  try{
    await page.getByRole('button',{name:'搜索教程',exact:true}).click()
    const modal=await page.locator('.VPLocalSearchBox').ariaSnapshot()
    assert(modal.includes('searchbox'),'search field observed')
    const query=page.getByRole('searchbox')
    await query.fill('理解和生成，究竟共享了什么')
    await page.waitForFunction(()=>Array.from(document.querySelectorAll('.VPLocalSearchBox a')).some(a=>(a.getAttribute('href')||'').includes('/course/16-multimodal/unified-multimodal')))
    checks.push({titleHits:await page.locator('.VPLocalSearchBox a').evaluateAll(es=>es.map(e=>({href:e.getAttribute('href'),text:e.textContent})))})
    await query.fill('zzqunifiednomatch987654321')
    await page.waitForFunction(()=>document.querySelectorAll('.VPLocalSearchBox a').length===0)
    await query.fill('夹角大于90度')
    await page.waitForFunction(()=>Array.from(document.querySelectorAll('.VPLocalSearchBox a')).some(a=>(a.getAttribute('href')||'').includes('/unified-multimodal#_7-7-')))
    const hits=await page.locator('.VPLocalSearchBox a').evaluateAll(es=>es.map(e=>({href:e.getAttribute('href'),text:e.textContent})))
    assert(hits.length<4&&hits.some(h=>h.href.includes('#_7-7-')),'fresh narrow body results')
    checks.push({bodyQuery:await query.inputValue(),hits})
    const shot='output/playwright/unified1617-formal/search-body-v2.png';await page.screenshot({path:shot});shots.push(shot)
    await page.locator('.VPLocalSearchBox a').filter({hasText:'7.7 先说明训练阶段，再讨论共享是否产生干扰'}).click()
    await page.waitForFunction(()=>location.hash.startsWith('#_7-7-')&&!document.querySelector('.VPLocalSearchBox'))
    await page.waitForFunction(()=>{const e=document.getElementById(decodeURIComponent(location.hash.slice(1)));return e&&e.getBoundingClientRect().top>=60&&e.getBoundingClientRect().top<300})
    checks.push({anchor:await page.evaluate(()=>({hash:location.hash,top:document.getElementById(decodeURIComponent(location.hash.slice(1))).getBoundingClientRect().top}))})
    await page.getByRole('navigation',{name:'Main Navigation',exact:true}).getByRole('link',{name:'系统课程',exact:true}).click()
    await page.waitForURL('**/zh-cn/course/')
    const dir=page.locator('.content-directory');assert((await dir.ariaSnapshot()).includes('筛选本目录'),'directory observed')
    await dir.getByRole('searchbox',{name:'筛选本目录',exact:true}).fill('理解和生成，究竟共享了什么')
    const links=dir.locator('.directory-group a');assert(await links.count()===1,'single course result')
    checks.push({directory:await links.first().getAttribute('href')});await links.first().click()
    await page.waitForURL('**/course/16-multimodal/unified-multimodal')
    assert(Object.values(page.unifiedFormalQA).every(a=>!a.length),'diagnostics')
    return {passed:true,checks,shots,diagnostics:page.unifiedFormalQA}
  }catch(e){return {passed:false,error:String(e),checks,shots,diagnostics:page.unifiedFormalQA}}
}
