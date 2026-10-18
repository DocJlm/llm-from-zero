async page => {
  const checks=[],shots=[],assert=(v,m)=>{if(!v)throw Error(m)}
  try{
    await page.getByRole('button',{name:'搜索教程',exact:true}).click()
    const modal=await page.locator('.VPLocalSearchBox').ariaSnapshot()
    assert(modal.includes('searchbox'),'search field observed')
    const query=page.getByRole('searchbox')
    await query.fill('让学习助手的图像和声音证据可以回看')
    await page.waitForFunction(()=>Array.from(document.querySelectorAll('.VPLocalSearchBox a')).some(a=>(a.getAttribute('href')||'').includes('/course/16-multimodal/multimodal-evidence-assistant')))
    checks.push({titleHits:await page.locator('.VPLocalSearchBox a').evaluateAll(es=>es.map(e=>({href:e.getAttribute('href'),text:e.textContent})))})
    await query.fill('zzqunifiednomatch987654321')
    await page.waitForFunction(()=>document.querySelectorAll('.VPLocalSearchBox a').length===0)
    await query.fill('同一逻辑资料换版时')
    await page.waitForFunction(()=>Array.from(document.querySelectorAll('.VPLocalSearchBox a')).some(a=>(a.getAttribute('href')||'').includes('/multimodal-evidence-assistant#_8-12-')))
    const hits=await page.locator('.VPLocalSearchBox a').evaluateAll(es=>es.map(e=>({href:e.getAttribute('href'),text:e.textContent})))
    assert(hits.length<4&&hits.some(h=>h.href.includes('#_8-12-')),'fresh narrow body results')
    checks.push({bodyQuery:await query.inputValue(),hits})
    const shot='output/playwright/evidence1618-formal/search-body-v2.png';await page.screenshot({path:shot});shots.push(shot)
    await page.locator('.VPLocalSearchBox a').filter({hasText:'8.12 同一资料换版，需要沿用资产身份'}).click()
    await page.waitForFunction(()=>location.hash.startsWith('#_8-12-')&&!document.querySelector('.VPLocalSearchBox'))
    await page.waitForFunction(()=>{const e=document.getElementById(decodeURIComponent(location.hash.slice(1)));return e&&e.getBoundingClientRect().top>=60&&e.getBoundingClientRect().top<300})
    checks.push({anchor:await page.evaluate(()=>({hash:location.hash,top:document.getElementById(decodeURIComponent(location.hash.slice(1))).getBoundingClientRect().top}))})
    await page.getByRole('navigation',{name:'Main Navigation',exact:true}).getByRole('link',{name:'系统课程',exact:true}).click()
    await page.waitForURL('**/zh-cn/course/')
    const dir=page.locator('.content-directory');assert((await dir.ariaSnapshot()).includes('筛选本目录'),'directory observed')
    await dir.getByRole('searchbox',{name:'筛选本目录',exact:true}).fill('让学习助手的图像和声音证据可以回看')
    const links=dir.locator('.directory-group a');assert(await links.count()===1,'single course result')
    checks.push({directory:await links.first().getAttribute('href')});await links.first().click()
    await page.waitForURL('**/course/16-multimodal/multimodal-evidence-assistant')
    assert(Object.values(page.evidenceQA).every(a=>!a.length),'diagnostics')
    return {passed:true,checks,shots,diagnostics:page.evidenceQA}
  }catch(e){return {passed:false,error:String(e),checks,shots,diagnostics:page.evidenceQA}}
}
