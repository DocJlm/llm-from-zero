async page => {
  const checks=[],assert=(ok,msg)=>{if(!ok)throw Error(msg)};
  try {
    await page.getByRole('button',{name:'搜索教程',exact:true}).click();
    await page.getByRole('searchbox').fill('视频里的先后关系');
    await page.waitForFunction(()=>[...document.querySelectorAll('.VPLocalSearchBox a')].some(a=>a.getAttribute('href').includes('/video-time-evidence')));
    const hits=await page.locator('.VPLocalSearchBox a').evaluateAll(es=>es.map(e=>({href:e.getAttribute('href'),text:e.textContent})));
    assert(hits.some(h=>h.text.includes('视频里的先后关系怎样保留')),'title search');checks.push({titleQuery:'视频里的先后关系',hits});
    await page.screenshot({path:'output/playwright/video1611/final-search-title.png',fullPage:false});
    await page.getByRole('searchbox').fill('705600');
    await page.waitForFunction(()=>[...document.querySelectorAll('.VPLocalSearchBox a')].some(a=>a.getAttribute('href').includes('/video-time-evidence#_6-1-')));
    const link=page.locator('.VPLocalSearchBox a[href*="/video-time-evidence#_6-1-"]').first();
    const hit=await link.evaluate(e=>({href:e.getAttribute('href'),text:e.textContent}));checks.push({bodyQuery:'705600',hit});
    await page.screenshot({path:'output/playwright/video1611/final-search-body.png',fullPage:false});
    await link.click();await page.waitForFunction(()=>location.hash.startsWith('#_6-1-')&&!document.querySelector('.VPLocalSearchBox'));
    await page.waitForFunction(()=>{const e=document.getElementById(decodeURIComponent(location.hash.slice(1)));return e&&e.getBoundingClientRect().top>=60&&e.getBoundingClientRect().top<300});
    const anchor=await page.evaluate(()=>{const e=document.getElementById(decodeURIComponent(location.hash.slice(1)));return {text:e.textContent,top:e.getBoundingClientRect().top,hash:location.hash}});checks.push({anchor});
    await page.screenshot({path:'output/playwright/video1611/final-search-anchor.png',fullPage:false});
    assert(Object.values(page.videoQA).every(a=>a.length===0),'diagnostics');
    return {passed:true,checks,diagnostics:page.videoQA};
  }catch(error){return {passed:false,error:String(error),checks,diagnostics:page.videoQA}}
}
