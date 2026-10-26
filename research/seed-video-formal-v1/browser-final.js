async page => {
 await page.goto('http://127.0.0.1:4227/llm-from-zero/zh-cn/papers/seedance-audio-video');await page.locator('[data-av-timeline]').waitFor();
 await page.setViewportSize({width:390,height:844});await page.evaluate(()=>document.documentElement.classList.add('dark'));
 await page.locator('[data-av-correct]').check();await page.locator('[data-av-swap]').check();
 await page.locator('.sv-scroll').last().evaluate(e=>{e.scrollLeft=e.scrollWidth;window.scrollTo({top:e.getBoundingClientRect().top+scrollY-95,behavior:'instant'})});
 await page.waitForTimeout(350);
 const darkColors=[];
 for(const selector of ['.sv-caution','.sv-good']){
  const color=await page.locator(selector).first().evaluate(el=>{
   const rgba=s=>{const a=s.match(/[\d.]+/g).map(Number);return a.length===3?[...a,1]:a};
   const blend=(c,b)=>c.slice(0,3).map((v,i)=>v*c[3]+b[i]*(1-c[3]));let bg=[255,255,255],chain=[];for(let p=el;p;p=p.parentElement)chain.push(p);
   for(const p of chain.reverse())bg=blend(rgba(getComputedStyle(p).backgroundColor),bg);const fg=blend(rgba(getComputedStyle(el).color),bg);
   const lum=a=>a.map(v=>v/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4).reduce((s,v,i)=>s+v*[.2126,.7152,.0722][i],0);const a=lum(fg),b=lum(bg);
   return {dark:document.documentElement.classList.contains('dark'),ratio:(Math.max(a,b)+.05)/(Math.min(a,b)+.05)};
  });if(!color.dark||color.ratio<4.5)throw Error('dark table contrast '+JSON.stringify(color));darkColors.push({selector,...color});
 }
 const screenshot='output/playwright/seed-video-formal-v1/visual/event-table-mobile-verified-dark.png';await page.screenshot({path:screenshot,animations:'disabled'});
 const audit=page.__seedVideoAudit;
 if(audit.errors.length||audit.consoleErrors.length||audit.consoleWarnings.length)throw Error(JSON.stringify(audit));
 const downloads=audit.failedRequests.filter(x=>x.reason==='net::ERR_ABORTED'&&x.url==='http://127.0.0.1:4227/llm-from-zero/labs/seed-video/seed-video-v1.zip');
 const startup=audit.failedRequests.filter(x=>x.reason==='net::ERR_CONNECTION_REFUSED'&&x.url==='http://127.0.0.1:4227/llm-from-zero/zh-cn/papers/seedance');
 if(startup.length!==2||downloads.length!==2||startup.length+downloads.length!==audit.failedRequests.length)throw Error('Unexpected request failure '+JSON.stringify(audit.failedRequests));
 return {passed:true,audit,expected_download_aborts:downloads.length,startup_connection_refusals:startup.length,unexplained_failures:0,darkColors,screenshot,prior_whole_book_hydration_warning_still_open:true};
}
