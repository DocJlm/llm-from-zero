async page => {
  const checks=[],shots=[],assert=(ok,m)=>{if(!ok)throw Error(m)};
  try {
    const headerSnapshot=await page.getByRole('banner').ariaSnapshot();assert(headerSnapshot.includes('搜索教程'),'fresh header search control');
    await page.getByRole('button',{name:'搜索教程',exact:true}).click();
    const modalSnapshot=await page.locator('.VPLocalSearchBox').ariaSnapshot();assert(modalSnapshot.includes('searchbox'),'fresh search input');
    const query=page.getByRole('searchbox');await query.fill('从噪声到图片，扩散在学什么');
    await page.waitForFunction(()=>[...document.querySelectorAll('.VPLocalSearchBox a')].some(a=>(a.getAttribute('href')||'').includes('/image-diffusion')));
    const titleHits=await page.locator('.VPLocalSearchBox a').evaluateAll(es=>es.map(e=>({href:e.getAttribute('href'),text:e.textContent})));
    assert(await query.inputValue()==='从噪声到图片，扩散在学什么','title query');checks.push({titleQuery:await query.inputValue(),titleHits});
    await page.screenshot({path:'output/playwright/diffusion1612-formal/search-title.png',fullPage:false});shots.push('output/playwright/diffusion1612-formal/search-title.png');
    await query.fill('窗口开始前');
    await page.waitForFunction(prev=>{const es=[...document.querySelectorAll('.VPLocalSearchBox a')];return es.some(e=>(e.getAttribute('href')||'').includes('/image-diffusion#_6-4-'))&&JSON.stringify(es.map(e=>e.getAttribute('href')))!==prev},JSON.stringify(titleHits.map(e=>e.href)));
    const bodyHits=await page.locator('.VPLocalSearchBox a').evaluateAll(es=>es.map(e=>({href:e.getAttribute('href'),text:e.textContent})));
    assert(await query.inputValue()==='窗口开始前','body query');checks.push({bodyQuery:await query.inputValue(),bodyHits,resultsChanged:true});
    await page.screenshot({path:'output/playwright/diffusion1612-formal/search-body.png',fullPage:false});shots.push('output/playwright/diffusion1612-formal/search-body.png');
    const target=bodyHits.find(e=>e.href.includes('/image-diffusion#_6-4-'));
    await page.locator('.VPLocalSearchBox a').filter({hasText:'6.4 一次优化更新'}).click();
    await page.waitForFunction(()=>location.hash.startsWith('#_6-4-')&&!document.querySelector('.VPLocalSearchBox'));
    await page.waitForFunction(()=>{const e=document.getElementById(decodeURIComponent(location.hash.slice(1)));return e&&e.getBoundingClientRect().top>=60&&e.getBoundingClientRect().top<300});
    const anchor=await page.evaluate(()=>{const e=document.getElementById(decodeURIComponent(location.hash.slice(1)));return {hash:location.hash,top:e.getBoundingClientRect().top,text:e.textContent}});checks.push({target,anchor});
    await page.screenshot({path:'output/playwright/diffusion1612-formal/search-anchor.png',fullPage:false});shots.push('output/playwright/diffusion1612-formal/search-anchor.png');
    assert(Object.values(page.formalDiffusionQA).every(a=>a.length===0),'diagnostics');
    return {passed:true,checks,shots,diagnostics:page.formalDiffusionQA};
  }catch(error){return {passed:false,error:String(error),checks,shots,diagnostics:page.formalDiffusionQA}}
}
