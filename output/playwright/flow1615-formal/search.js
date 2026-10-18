async page => {
  const checks=[],shots=[],assert=(v,m)=>{if(!v)throw Error(m)};
  try{
    const header=await page.getByRole('banner').ariaSnapshot();assert(header.includes('搜索教程'),'fresh header search');
    await page.getByRole('button',{name:'搜索教程',exact:true}).click();const modal=await page.locator('.VPLocalSearchBox').ariaSnapshot();assert(modal.includes('searchbox'),'fresh searchbox');
    const query=page.getByRole('searchbox');await query.fill('从噪声走向数据，速度该怎样学习');
    await page.waitForFunction(()=>[...document.querySelectorAll('.VPLocalSearchBox a')].some(a=>(a.getAttribute('href')||'').includes('/flow-matching')));
    const titleHits=await page.locator('.VPLocalSearchBox a').evaluateAll(es=>es.map(e=>({href:e.getAttribute('href'),text:e.textContent})));
    checks.push({titleQuery:await query.inputValue(),titleHits});await page.screenshot({path:'output/playwright/flow1615-formal/search-title.png'});shots.push('output/playwright/flow1615-formal/search-title.png');
    await query.fill('积分因子');
    await page.waitForFunction(prev=>{const es=[...document.querySelectorAll('.VPLocalSearchBox a')];return es.some(e=>(e.getAttribute('href')||'').includes('/flow-matching#_8-4-'))&&JSON.stringify(es.map(e=>e.getAttribute('href')))!==prev},JSON.stringify(titleHits.map(e=>e.href)));
    const bodyHits=await page.locator('.VPLocalSearchBox a').evaluateAll(es=>es.map(e=>({href:e.getAttribute('href'),text:e.textContent})));
    checks.push({bodyQuery:await query.inputValue(),bodyHits,resultsChanged:true});await page.screenshot({path:'output/playwright/flow1615-formal/search-body.png'});shots.push('output/playwright/flow1615-formal/search-body.png');
    const target=bodyHits.find(e=>e.href.includes('/flow-matching#_8-4-'));assert(target,'observed body target');
    await page.locator('.VPLocalSearchBox a').filter({hasText:'8.4 给正确速度加一点偏差'}).click();
    await page.waitForFunction(()=>location.hash.startsWith('#_8-4-')&&!document.querySelector('.VPLocalSearchBox'));
    await page.waitForFunction(()=>{const e=document.getElementById(decodeURIComponent(location.hash.slice(1)));return e&&e.getBoundingClientRect().top>=60&&e.getBoundingClientRect().top<300});
    const anchor=await page.evaluate(()=>{const e=document.getElementById(decodeURIComponent(location.hash.slice(1)));return {hash:location.hash,top:e.getBoundingClientRect().top,text:e.textContent}});checks.push({target,anchor});
    await page.screenshot({path:'output/playwright/flow1615-formal/search-anchor.png'});shots.push('output/playwright/flow1615-formal/search-anchor.png');
    await page.getByRole('navigation',{name:'Main Navigation',exact:true}).getByRole('link',{name:'系统课程',exact:true}).click();await page.waitForURL('**/zh-cn/course/');
    const directory=page.locator('.content-directory'),snapshot=await directory.ariaSnapshot();assert(snapshot.includes('筛选本目录'),'fresh directory filter');
    await directory.getByRole('searchbox',{name:'筛选本目录',exact:true}).fill('从噪声走向数据');
    const results=directory.locator('.directory-group a');assert(await results.count()===1,'one filtered directory article');
    const href=await results.first().getAttribute('href');assert(href.endsWith('/flow-matching'),'directory links new page');checks.push({courseDirectoryFilter:true,href,count:await directory.getByRole('status').textContent()});
    await page.screenshot({path:'output/playwright/flow1615-formal/course-directory.png'});shots.push('output/playwright/flow1615-formal/course-directory.png');
    await results.first().click();await page.waitForURL('**/flow-matching');await page.waitForFunction(()=>document.querySelectorAll('[data-flow-mode]').length===6);
    assert(Object.values(page.formalFlowQA).every(a=>a.length===0),'diagnostics');return {passed:true,checks,shots,diagnostics:page.formalFlowQA};
  }catch(error){return {passed:false,error:String(error),checks,shots,diagnostics:page.formalFlowQA}}
}
