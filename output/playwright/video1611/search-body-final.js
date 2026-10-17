async page => {
  const checks=[],assert=(ok,msg)=>{if(!ok)throw Error(msg)};
  try {
    await page.getByRole('button',{name:'搜索教程',exact:true}).click();
    await page.getByRole('searchbox').fill('705600');
    // Unlike the earlier title-result check, wait until the previous sixteen hits disappear.
    await page.waitForFunction(()=>{const a=[...document.querySelectorAll('.VPLocalSearchBox a')];return a.length===1&&a[0].getAttribute('href').includes('/video-time-evidence#_6-1-')});
    const query=await page.getByRole('searchbox').inputValue();
    const hits=await page.locator('.VPLocalSearchBox a').evaluateAll(es=>es.map(e=>({href:e.getAttribute('href'),text:e.textContent})));
    assert(query==='705600'&&hits.length===1,'new query result completed');
    checks.push({query,hits,previousTitleHits:16});
    await page.screenshot({path:'output/playwright/video1611/final-search-body-v2.png',fullPage:false});
    await page.locator('.VPLocalSearchBox a').click();await page.waitForFunction(()=>location.hash.startsWith('#_6-1-')&&!document.querySelector('.VPLocalSearchBox'));
    await page.waitForFunction(()=>{const e=document.getElementById(decodeURIComponent(location.hash.slice(1)));return e&&e.getBoundingClientRect().top>=60&&e.getBoundingClientRect().top<300});
    const anchor=await page.evaluate(()=>{const e=document.getElementById(decodeURIComponent(location.hash.slice(1)));return {text:e.textContent,top:e.getBoundingClientRect().top,hash:location.hash}});checks.push({anchor});
    await page.screenshot({path:'output/playwright/video1611/final-search-anchor-v2.png',fullPage:false});
    assert(Object.values(page.videoQA).every(a=>a.length===0),'diagnostics');
    return {passed:true,checks,diagnostics:page.videoQA};
  }catch(error){return {passed:false,error:String(error),checks,diagnostics:page.videoQA}}
}
