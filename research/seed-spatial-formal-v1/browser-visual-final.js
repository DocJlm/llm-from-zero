async page => {
 const assert=(v,m)=>{if(!v)throw Error(m)},rows=[],screenshots=[];
 const contrast=async selector=>page.locator(selector).first().evaluate(el=>{
  const rgba=s=>{const a=s.match(/[\d.]+/g).map(Number);return a.length===3?[...a,1]:a},blend=(c,b)=>c.slice(0,3).map((v,i)=>v*c[3]+b[i]*(1-c[3]));
  let bg=[255,255,255],chain=[];for(let p=el;p;p=p.parentElement)chain.push(p);for(const p of chain.reverse())bg=blend(rgba(getComputedStyle(p).backgroundColor),bg);
  const fg=blend(rgba(getComputedStyle(el).color),bg),lum=a=>a.map(v=>v/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4).reduce((s,v,i)=>s+v*[.2126,.7152,.0722][i],0),l1=lum(fg),l2=lum(bg);
  return {foreground:fg,background:bg,ratio:(Math.max(l1,l2)+.05)/(Math.min(l1,l2)+.05)};
 });
 await page.goto('http://127.0.0.1:4230/llm-from-zero/zh-cn/papers/depth-anything-3');await page.locator('[data-spatial-camera]').waitFor();await page.locator('[data-spatial-evaluation]').waitFor();
 for(const widget of ['camera','evaluation'])for(const width of [320,390,768,1365])for(const dark of [false,true]){
  await page.setViewportSize({width,height:900});await page.evaluate(v=>document.documentElement.classList.toggle('dark',v),dark);await page.waitForTimeout(120);
  const root='[data-spatial-'+widget+']';await page.locator(root).evaluate(e=>window.scrollTo({top:e.getBoundingClientRect().top+scrollY-95,behavior:'instant'}));
  const metrics=await page.locator(root).evaluate(e=>({width:e.getBoundingClientRect().width,scroll:e.scrollWidth,font:getComputedStyle(e).fontSize,document:document.documentElement.scrollWidth,tableFonts:[...e.querySelectorAll('td,th')].map(x=>getComputedStyle(x).fontSize),svgs:[...e.querySelectorAll('svg')].map(x=>({width:x.getBoundingClientRect().width,height:x.getBoundingClientRect().height}))}));
  assert(metrics.document<=width+1&&metrics.scroll<=metrics.width+1,'overflow');assert(metrics.font==='22px','reader font');assert(metrics.tableFonts.every(x=>Math.abs(parseFloat(x)-19.8)<.01),'table inherits scaling');assert(metrics.svgs.every(x=>x.width>0&&x.height>0),'SVG render');
  const colors=[];for(const selector of [root+' header',root+' .ss-note',root+' label',root+' .ss-card b',root+' figcaption .ss-pred']){const c=await contrast(selector);assert(c.ratio>=4.5,'contrast '+selector+' '+c.ratio);colors.push({selector,...c})}
  const file=`output/playwright/seed-spatial-formal-v1/visual-final/${widget}-${width}-${dark?'dark':'light'}.png`;await page.screenshot({path:file,animations:'disabled'});screenshots.push(file);rows.push({widget,width,dark,metrics,colors});
 }
 await page.setViewportSize({width:390,height:844});await page.locator('[data-camera-wrong]').check();await page.locator('[data-camera-error]').scrollIntoViewIfNeeded();const cameraWarning=await contrast('[data-camera-error]');assert(cameraWarning.ratio>=4.5,'camera warning');
 await page.screenshot({path:'output/playwright/seed-spatial-formal-v1/visual-final/unit-ray-warning.png',animations:'disabled'});screenshots.push('output/playwright/seed-spatial-formal-v1/visual-final/unit-ray-warning.png');
 await page.locator('[data-eval-observation]').selectOption('invalid');await page.locator('[data-eval-failure]').scrollIntoViewIfNeeded();const invalidWarning=await contrast('[data-eval-failure]');assert(invalidWarning.ratio>=4.5,'invalid warning');
 await page.screenshot({path:'output/playwright/seed-spatial-formal-v1/visual-final/invalid-points.png',animations:'disabled'});screenshots.push('output/playwright/seed-spatial-formal-v1/visual-final/invalid-points.png');
 await page.locator('[data-eval-reset]').click();await page.locator('[data-camera-reset]').click();
 return {passed:true,widget_layout_combinations:16,contrast_cases:82,rows,screenshots,cameraWarning,invalidWarning,audit:page.__seedSpatialAudit};
}
