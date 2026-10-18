async page => {
  const checks=[],shots=[],assert=(v,m)=>{if(!v)throw Error(m)};
  try{
    await page.getByRole('button',{name:'搜索教程',exact:true}).click();const modal=await page.locator('.VPLocalSearchBox').ariaSnapshot();assert(modal.includes('searchbox'),'search field observed');
    const query=page.getByRole('searchbox');await query.fill('怎样让生成的画面连续发生');
    await page.waitForFunction(()=>[...document.querySelectorAll('.VPLocalSearchBox a')].some(a=>(a.getAttribute('href')||'').includes('/course/16-multimodal/video-generation')));
    const titleHits=await page.locator('.VPLocalSearchBox a').evaluateAll(es=>es.map(e=>({href:e.getAttribute('href'),text:e.textContent})));checks.push({titleHits});
    await query.fill('全局有效总量');
    await page.waitForFunction(()=>[...document.querySelectorAll('.VPLocalSearchBox a')].some(a=>(a.getAttribute('href')||'').includes('/video-generation#_8-14-')));
    const bodyHits=await page.locator('.VPLocalSearchBox a').evaluateAll(es=>es.map(e=>({href:e.getAttribute('href'),text:e.textContent})));checks.push({bodyQuery:await query.inputValue(),bodyHits});
    const target=bodyHits.find(e=>e.href.includes('/video-generation#_8-14-'));assert(target,'specific body match');
    const shot='output/playwright/video-generation1616-formal/search-body.png';await page.screenshot({path:shot});shots.push(shot);
    await page.locator('.VPLocalSearchBox a').filter({hasText:'8.14 多张卡分别能帮什么忙'}).click();
    await page.waitForFunction(()=>location.hash.startsWith('#_8-14-')&&!document.querySelector('.VPLocalSearchBox'));
    await page.waitForFunction(()=>{const e=document.getElementById(decodeURIComponent(location.hash.slice(1)));return e&&e.getBoundingClientRect().top>=60&&e.getBoundingClientRect().top<300});
    checks.push({anchor:await page.evaluate(()=>({hash:location.hash,top:document.getElementById(decodeURIComponent(location.hash.slice(1))).getBoundingClientRect().top}))});
    await page.getByRole('navigation',{name:'Main Navigation',exact:true}).getByRole('link',{name:'系统课程',exact:true}).click();await page.waitForURL('**/zh-cn/course/');
    const dir=page.locator('.content-directory');assert((await dir.ariaSnapshot()).includes('筛选本目录'),'directory input');
    await dir.getByRole('searchbox',{name:'筛选本目录',exact:true}).fill('怎样让生成的画面连续发生');const links=dir.locator('.directory-group a');assert(await links.count()===1,'single directory result');
    checks.push({directory:await links.first().getAttribute('href')});await links.first().click();await page.waitForURL('**/video-generation');
    assert(Object.values(page.videoFormalQA).every(a=>!a.length),'diagnostics');return {passed:true,checks,shots,diagnostics:page.videoFormalQA};
  }catch(e){return {passed:false,error:String(e),checks,shots,diagnostics:page.videoFormalQA}}
}
