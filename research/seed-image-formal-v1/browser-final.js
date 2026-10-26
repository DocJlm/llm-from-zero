async page => {
  await page.setViewportSize({width:390,height:844});
  await page.locator('[data-reward-contract]').waitFor();
  await page.locator('[data-reward-reset]').click();
  await page.locator('[data-reward-mode]').selectOption('binary');
  await page.locator('[data-reward-empty]').click();
  await page.locator('[data-reward-zero]').click();
  await page.evaluate(()=>document.documentElement.classList.add('dark'));
  await page.locator('[data-reward-winner]').evaluate(e=>window.scrollTo({top:e.getBoundingClientRect().top+scrollY-120,behavior:'instant'}));
  const warning=await page.locator('.si-verdict.warning strong').evaluate(el=>{
    const rgba=s=>{const a=s.match(/[\d.]+/g).map(Number);return a.length===3?[...a,1]:a};
    const blend=(c,b)=>c.slice(0,3).map((v,i)=>v*c[3]+b[i]*(1-c[3]));
    let bg=[255,255,255],chain=[];for(let p=el;p;p=p.parentElement)chain.push(p);
    for(const p of chain.reverse())bg=blend(rgba(getComputedStyle(p).backgroundColor),bg);
    const fg=blend(rgba(getComputedStyle(el).color),bg);
    const lum=a=>a.map(v=>v/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4).reduce((s,v,i)=>s+v*[.2126,.7152,.0722][i],0);
    const a=lum(fg),b=lum(bg);return {text:el.textContent,ratio:(Math.max(a,b)+.05)/(Math.min(a,b)+.05)};
  });
  if(warning.ratio<4.5)throw Error('dark warning contrast');
  const screenshot='output/playwright/seed-image-formal-v1/visual/empty-denominator-mobile-dark.png';
  await page.screenshot({path:screenshot,animations:'disabled'});
  const audit=page.__seedImageAudit;
  if(audit.errors.length||audit.consoleErrors.length||audit.consoleWarnings.length)throw Error('runtime error/warning');
  const startup=audit.failedRequests.filter(x=>x.reason==='net::ERR_CONNECTION_REFUSED'&&x.url==='http://127.0.0.1:4226/llm-from-zero/zh-cn/papers/rewarddance');
  const downloads=audit.failedRequests.filter(x=>x.reason==='net::ERR_ABORTED'&&x.url==='http://127.0.0.1:4226/llm-from-zero/labs/seed-image/seed-image-v1.zip');
  if(startup.length!==3||downloads.length!==2||audit.failedRequests.length!==5)throw Error('unexpected request failure');
  return {passed:true,warning,screenshot,audit,startup_connection_refusals:3,expected_download_aborts:2,unexplained_failures:0,prior_whole_book_hydration_warning_still_open:true};
}
