async page => {
 const assert=(v,m)=>{if(!v)throw Error(m)},base='http://127.0.0.1:4226/llm-from-zero/zh-cn/',rows=[],screenshots=[];
 const contrast=async(selector)=>page.locator(selector).first().evaluate(el=>{
  const rgba=s=>{const a=s.match(/[\d.]+/g).map(Number);return a.length===3?[...a,1]:a};
  const blend=(c,b)=>c.slice(0,3).map((v,i)=>v*c[3]+b[i]*(1-c[3]));
  let bg=[255,255,255],chain=[];for(let p=el;p;p=p.parentElement)chain.push(p);
  for(const p of chain.reverse())bg=blend(rgba(getComputedStyle(p).backgroundColor),bg);
  const fg=blend(rgba(getComputedStyle(el).color),bg);
  const lum=a=>a.map(v=>v/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4).reduce((s,v,i)=>s+v*[.2126,.7152,.0722][i],0);
  const l1=lum(fg),l2=lum(bg);return {foreground:fg,background:bg,ratio:(Math.max(l1,l2)+.05)/(Math.min(l1,l2)+.05)};
 });
 for(const [slug,widget] of [['papers/rewarddance','[data-reward-contract]'],['papers/hyper-bagel','[data-image-acceleration]']]){
  await page.goto(base+slug);await page.locator(widget).waitFor();
  for(const width of [390,1365])for(const dark of [false,true]){
   await page.setViewportSize({width,height:900});await page.evaluate(v=>document.documentElement.classList.toggle('dark',v),dark);
   if(slug==='papers/rewarddance'){await page.locator('[data-reward-reset]').click();await page.locator('[data-reward-mode]').selectOption('binary')}
   else await page.locator('[data-image-reset]').click();
   await page.locator(widget).evaluate(e=>window.scrollTo({top:e.getBoundingClientRect().top+scrollY-95,behavior:'instant'}));await page.waitForTimeout(200);
   const file=`output/playwright/seed-image-formal-v1/visual/${slug.split('/')[1]}-${width}-${dark?'dark':'light'}.png`;
   await page.screenshot({path:file,animations:'disabled'});screenshots.push(file);
   const selectors=slug==='papers/rewarddance'?['.seed-image-lab header','.si-score','.si-verdict strong','.si-bar-label']:['.seed-image-lab header','.si-verdict strong','.si-table .si-down','.si-note'];
   const colors=[];for(const selector of selectors){const c=await contrast(selector);assert(c.ratio>=4.5,'contrast '+selector+' '+c.ratio);colors.push({selector,...c})}
   rows.push({slug,width,dark,colors});
  }
 }
 await page.setViewportSize({width:390,height:844});await page.locator('[data-image-task]').selectOption('editing');await page.locator('[data-image-calls]').selectOption('1');
 await page.locator('.si-scroll').evaluate(e=>{e.scrollLeft=e.scrollWidth;window.scrollTo({top:e.getBoundingClientRect().top+scrollY-120,behavior:'instant'})});
 const table='output/playwright/seed-image-formal-v1/visual/editing-one-mobile.png';await page.screenshot({path:table,animations:'disabled'});screenshots.push(table);
 await page.goto(base+'papers/rewarddance');await page.locator('[data-reward-contract]').waitFor();await page.locator('[data-reward-mode]').selectOption('binary');await page.locator('[data-reward-empty]').click();await page.locator('[data-reward-zero]').click();
 await page.locator('[data-reward-winner]').evaluate(e=>window.scrollTo({top:e.getBoundingClientRect().top+scrollY-120,behavior:'instant'}));
 const empty='output/playwright/seed-image-formal-v1/visual/empty-denominator-mobile.png';await page.screenshot({path:empty,animations:'disabled'});screenshots.push(empty);
 const warning=await contrast('.si-verdict.warning strong');assert(warning.ratio>=4.5,'warning contrast');
 return {passed:true,visual_states:screenshots.length,contrast_cases:rows.reduce((n,x)=>n+x.colors.length,0)+1,rows,warning,screenshots,audit:page.__seedImageAudit};
}
