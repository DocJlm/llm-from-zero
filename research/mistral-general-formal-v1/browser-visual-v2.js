async page => {
 const assert=(v,m)=>{if(!v)throw Error(m)},rows=[],screenshots=[];
 const contrast=async selector=>page.locator(selector).first().evaluate(el=>{
  const rgba=s=>{const a=s.match(/[\d.]+/g).map(Number);return a.length===3?[...a,1]:a},blend=(c,b)=>c.slice(0,3).map((v,i)=>v*c[3]+b[i]*(1-c[3]));
  let bg=[255,255,255],chain=[];for(let p=el;p;p=p.parentElement)chain.push(p);for(const p of chain.reverse())bg=blend(rgba(getComputedStyle(p).backgroundColor),bg);
  const fg=blend(rgba(getComputedStyle(el).color),bg),lum=a=>a.map(v=>v/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4).reduce((s,v,i)=>s+v*[.2126,.7152,.0722][i],0),l1=lum(fg),l2=lum(bg);
  return {foreground:fg,background:bg,ratio:(Math.max(l1,l2)+.05)/(Math.min(l1,l2)+.05)};
 });
 let contrastCount=0;
 for(const [slug,root,name] of [['labs/revision-ledger','[data-revision-ledger]','ledger'],['models/mistral-general-models','[data-mistral-resource]','resource']]){
  await page.goto('http://127.0.0.1:4234/llm-from-zero/zh-cn/'+slug);await page.locator(root).waitFor();await page.waitForLoadState('networkidle');await page.waitForTimeout(1100);
  if(name==='ledger'){await page.locator('[data-ledger-cancel="1"]').check();await page.locator('[data-ledger-cancel="3"]').check()}else await page.locator('[data-resource-draft]').check();
  for(const width of [320,390,768,1365])for(const dark of [false,true]){
   await page.setViewportSize({width,height:900});await page.evaluate(v=>document.documentElement.classList.toggle('dark',v),dark);await page.waitForTimeout(600);
   await page.locator(root).evaluate(e=>window.scrollTo({top:e.getBoundingClientRect().top+scrollY-95,behavior:'instant'}));
   const metrics=await page.locator(root).evaluate(e=>({observedDark:document.documentElement.classList.contains('dark'),width:e.getBoundingClientRect().width,scroll:e.scrollWidth,font:getComputedStyle(e).fontSize,document:document.documentElement.scrollWidth,
    tableFonts:[...e.querySelectorAll('td,th')].map(x=>getComputedStyle(x).fontSize),controls:[...e.querySelectorAll('button,input[type="range"],select')].map(x=>({height:x.getBoundingClientRect().height,width:x.getBoundingClientRect().width}))}));
   assert(metrics.observedDark===dark,'theme');assert(metrics.document<=width+1&&metrics.scroll<=metrics.width+1,'overflow');assert(metrics.font==='22px','reader font');assert(metrics.tableFonts.every(x=>Math.abs(parseFloat(x)-19.8)<.01),'table font');assert(metrics.controls.every(x=>x.height>=44),'control height');
   const selectors=[root+' header',root+' .mg-note',root+' label',root+' button',name==='ledger'?root+' .mg-answer b':root+' .mg-totals b'];
   if(name==='ledger')selectors.push(root+' td strong',root+' .mg-events li>span');
   const colors=[];for(const selector of selectors){const c=await contrast(selector);assert(c.ratio>=4.5,'contrast '+selector+' '+c.ratio);colors.push({selector,...c});contrastCount++}
   const file=`output/playwright/mistral-general-formal-v1/production-v1/visual-stable/${name}-${width}-${dark?'dark':'light'}.png`;await page.screenshot({path:file,animations:'disabled'});screenshots.push(file);rows.push({name,width,dark,metrics,colors});
  }
  if(name==='ledger'){
   await page.setViewportSize({width:390,height:900});await page.evaluate(()=>document.documentElement.classList.add('dark'));await page.locator(root+' .mg-scroll').scrollIntoViewIfNeeded();
   const file='output/playwright/mistral-general-formal-v1/production-v1/visual-stable/ledger-errors-390-dark.png';await page.screenshot({path:file,animations:'disabled'});screenshots.push(file);
  }
  await page.locator(name==='ledger'?'[data-ledger-reset]':'[data-resource-reset]').click();
 }
 return {passed:true,widget_layout_combinations:16,contrast_cases:contrastCount,rows,screenshots,audit:page.__mistralGeneralAudit};
}
