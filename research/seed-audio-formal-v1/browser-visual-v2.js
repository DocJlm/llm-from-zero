async page => {
 const assert=(v,m)=>{if(!v)throw Error(m)},base='http://127.0.0.1:4228/llm-from-zero/zh-cn/',rows=[],screenshots=[];
 const contrast=async(selector)=>page.locator(selector).first().evaluate(el=>{
  const rgba=s=>{const a=s.match(/[\d.]+/g).map(Number);return a.length===3?[...a,1]:a};
  const blend=(c,b)=>c.slice(0,3).map((v,i)=>v*c[3]+b[i]*(1-c[3]));
  let bg=[255,255,255],chain=[];for(let p=el;p;p=p.parentElement)chain.push(p);
  for(const p of chain.reverse())bg=blend(rgba(getComputedStyle(p).backgroundColor),bg);
  const fg=blend(rgba(getComputedStyle(el).color),bg);
  const lum=a=>a.map(v=>v/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4).reduce((s,v,i)=>s+v*[.2126,.7152,.0722][i],0);
  const l1=lum(fg),l2=lum(bg);return {foreground:fg,background:bg,ratio:(Math.max(l1,l2)+.05)/(Math.min(l1,l2)+.05)};
 });
 for(const slug of ['seed-asr','clasi','seed-liveinterpret']){
  await page.goto(base+'papers/'+slug);await page.locator('.seed-audio-lab').waitFor();
  for(const width of [390,1365])for(const dark of [false,true]){
   await page.setViewportSize({width,height:900});await page.evaluate(v=>document.documentElement.classList.toggle('dark',v),dark);await page.waitForTimeout(350);
   await page.locator('.seed-audio-lab').evaluate(e=>window.scrollTo({top:e.getBoundingClientRect().top+scrollY-95,behavior:'instant'}));
   const file=`output/playwright/seed-audio-formal-v1/visual-v2/${slug}-${width}-${dark?'dark':'light'}.png`;
   await page.screenshot({path:file,animations:'disabled'});screenshots.push(file);
   const colors=[];for(const selector of ['.seed-audio-lab header','.sa-note','.seed-audio-lab label',slug==='clasi'?'.sa-card b':'.sa-result strong']){
    const c=await contrast(selector);assert(c.ratio>=4.5,'contrast '+selector+' '+c.ratio);colors.push({selector,...c});}
   rows.push({slug,width,dark,colors});
  }
 }
 const set=async(s,v)=>{await page.locator(s).evaluate((e,v)=>{e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}))},String(v));await page.waitForTimeout(50)};
 await page.setViewportSize({width:390,height:844});await set('[data-reward-gain]',6);await set('[data-reward-kl]',0);
 await page.locator('[data-reward-factor]').scrollIntoViewIfNeeded();
 const warning=await contrast('.sa-result.warning strong');assert(warning.ratio>=4.5,'reward warning');
 const warningFile='output/playwright/seed-audio-formal-v1/visual-v2/reward-negative-mobile-dark.png';await page.screenshot({path:warningFile,animations:'disabled'});screenshots.push(warningFile);
 await page.goto(base+'papers/seed-asr');await page.locator('[data-context-speech]').waitFor();await page.evaluate(()=>document.documentElement.classList.add('dark'));await page.waitForTimeout(350);
 await set('[data-context-threshold]',.9);await page.locator('.sa-result.warning').scrollIntoViewIfNeeded();
 const empty=await contrast('.sa-result.warning strong');assert(empty.ratio>=4.5,'empty warning');
 const file='output/playwright/seed-audio-formal-v1/visual-v2/empty-candidates-mobile-dark.png';await page.screenshot({path:file,animations:'disabled'});screenshots.push(file);
 await page.locator('[data-context-reset]').click();const scroll=page.locator('.sa-scroll');await scroll.evaluate(e=>{e.scrollLeft=e.scrollWidth;window.scrollTo({top:e.getBoundingClientRect().top+scrollY-95,behavior:'instant'})});
 const pass=await contrast('.sa-tag:not(.warning)'),fail=await contrast('.sa-tag.warning');assert(pass.ratio>=4.5&&fail.ratio>=4.5,'table status');
 const table='output/playwright/seed-audio-formal-v1/visual-v2/context-table-mobile-dark.png';await page.screenshot({path:table,animations:'disabled'});screenshots.push(table);
 return {passed:true,contrast_cases:52,rows,warning,empty,pass,fail,screenshots,audit:page.__seedAudioAudit};
}
