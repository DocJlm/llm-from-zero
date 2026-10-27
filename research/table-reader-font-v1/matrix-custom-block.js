async page => {
 const request={"id":"custom-block","slug":"course/01-understanding-models/model-parameters-training","target":".custom-block table"},base='http://127.0.0.1:4230/llm-from-zero/zh-cn/',rows=[],screenshots=[];
 const assert=(v,m)=>{if(!v)throw Error(m)};
 const response=await page.goto(base+request.slug);assert(response.status()===200,'route');await page.locator('.reading-toolbar').waitFor();await page.waitForLoadState('networkidle');
 const tables=page.locator('.vp-doc table');const index=await tables.evaluateAll((ts,target)=>{
  if(!ts.length)return -1;
  if(target==='widest')return ts.reduce((best,t,i)=>(t.querySelector('tr')?.children.length??0)>(ts[best].querySelector('tr')?.children.length??0)?i:best,0);
  if(target==='scoped')return ts.findIndex(t=>t.getAttributeNames().some(n=>n.startsWith('data-v-')));
  return ts.findIndex(t=>t.matches(target));
 },request.target);
 assert(index>=0,'target table '+request.slug);const target=tables.nth(index);
 await target.evaluate(t=>{for(let p=t;p;p=p.parentElement)if(p.tagName==='DETAILS')p.open=true});
 for(const size of [16,18,22]){
  await page.getByRole('button',{name:'阅读设置',exact:true}).click();const slider=page.locator('#reading-preferences input[min="16"]');await slider.focus();await slider.press('Home');for(let n=16;n<size;n++)await slider.press('ArrowRight');await slider.press('Escape');
  await page.waitForFunction(size=>JSON.parse(localStorage.getItem('llm0-reading-prefs')).fontSize===size,size);
  for(const width of [320,390,768,1365])for(const dark of [false,true]){
   await page.setViewportSize({width,height:900});await page.evaluate(v=>document.documentElement.classList.toggle('dark',v),dark);await page.waitForTimeout(300);
   await target.evaluate(t=>window.scrollTo({top:t.getBoundingClientRect().top+scrollY-120,behavior:'instant'}));
   const metric=await target.evaluate(t=>{const d=document.querySelector('.vp-doc'),r=t.getBoundingClientRect();return {readerFont:getComputedStyle(d).fontSize,tableFont:getComputedStyle(t).fontSize,cellFonts:[...new Set([...t.querySelectorAll('th,td')].map(e=>getComputedStyle(e).fontSize))],width:r.width,scroll:t.scrollWidth,documentWidth:document.documentElement.scrollWidth,viewport:innerWidth,caption:(t.caption?.textContent||t.querySelector('tr')?.textContent||'').slice(0,120)}});
   assert(metric.readerFont===size+'px','real preference applied');assert(metric.documentWidth<=width+1,'page horizontal overflow '+JSON.stringify(metric));
   rows.push({size,width,dark,...metric});
   if((size===22&&[390,1365].includes(width))||(size===16&&width===390&&!dark&&['reference-prefix','image-mask','proof','attention','chatglm'].includes(request.id))){
    const file=`output/playwright/table-reader-font-v1/matrix/${request.id}-${width}-${dark?'dark':'light'}${size===16?'-16px':''}.png`;await page.screenshot({path:file,animations:'disabled'});screenshots.push(file);
   }
  }
 }
 await page.setViewportSize({width:390,height:900});await target.scrollIntoViewIfNeeded();
 const handle=await target.evaluateHandle(t=>{for(let e=t;e&&e!==document.querySelector('.vp-doc');e=e.parentElement)if(['auto','scroll'].includes(getComputedStyle(e).overflowX)&&e.scrollWidth>e.clientWidth+2)return e;return null});
 const scroller=handle.asElement();let scrolling={available:false};
 if(scroller){
  await scroller.evaluate(e=>e.scrollLeft=0);await scroller.hover();await page.mouse.wheel(300,0);await page.waitForTimeout(200);const wheel=await scroller.evaluate(e=>e.scrollLeft);
  await scroller.evaluate(e=>e.scrollLeft=0);await scroller.focus();const focused=await scroller.evaluate(e=>document.activeElement===e);await page.keyboard.press('ArrowRight');await page.waitForTimeout(200);const keyboard=await scroller.evaluate(e=>e.scrollLeft);
  scrolling={available:true,wheel_delta:wheel,focus_accepted:focused,keyboard_delta:keyboard};assert(wheel>0,'native horizontal scroll');
 }
 await page.reload();await page.locator('.reading-toolbar').waitFor();const restored=await page.evaluate(()=>({size:JSON.parse(localStorage.getItem('llm0-reading-prefs')).fontSize,actual:getComputedStyle(document.querySelector('.vp-doc')).fontSize}));assert(restored.size===22&&restored.actual==='22px','preference restore');
 return {passed:true,slug:request.slug,states:rows.length,rows,screenshots,scrolling,preference_restored:true};
}
