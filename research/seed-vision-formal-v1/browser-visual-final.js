async page => {
 const assert=(x,m)=>{if(!x)throw Error(m)},base='http://127.0.0.1:4225/llm-from-zero/zh-cn/',rows=[],screenshots=[];
 const screenshot=async(name)=>{const p='output/playwright/seed-vision-formal-v1/visual-final-v2/'+name+'.png';await page.screenshot({path:p,animations:'disabled'});screenshots.push(p)};
 const ready=async()=>{await page.waitForFunction(()=>!!document.querySelector('#app')?.__vue_app__);await page.locator('.reading-toolbar').waitFor();await page.waitForTimeout(350);await page.waitForFunction(()=>getComputedStyle(document.documentElement).getPropertyValue('--ev-doc-font-size').trim()==='22px')};
 const scroll=async(selector)=>{await page.locator(selector).evaluate(e=>window.scrollTo({top:e.getBoundingClientRect().top+scrollY-115,behavior:'instant'}));await page.waitForTimeout(220);const top=await page.locator(selector).evaluate(e=>e.getBoundingClientRect().top);assert(Math.abs(top-115)<5,selector+' capture position '+top)};
 const contrast=async(selector)=>page.locator(selector).evaluate(e=>{
  const parse=s=>{const n=s.match(/[\d.]+/g).map(Number);return {rgb:n.slice(0,3),a:n[3]??1}};
  const linear=v=>{v/=255;return v<=.04045?v/12.92:((v+.055)/1.055)**2.4};
  const ratio=(fg,bg)=>{const rgb=fg.rgb.map((x,i)=>x*fg.a+bg.rgb[i]*(1-fg.a));const l=x=>.2126*linear(x[0])+.7152*linear(x[1])+.0722*linear(x[2]);const a=l(rgb),b=l(bg.rgb);return (Math.max(a,b)+.05)/(Math.min(a,b)+.05)};
  const root=e.closest('.seed-vision-lab'),rs=getComputedStyle(root),cs=getComputedStyle(e),background=cs.backgroundColor==='rgba(0, 0, 0, 0)'?rs.backgroundColor:cs.backgroundColor;
  return {color:cs.color,background,ratio:ratio(parse(cs.color),parse(background)),accent:rs.getPropertyValue('--seed-color').trim(),font:rs.fontSize};
 });
 for(const width of [1365,390])for(const dark of [false,true]){
  await page.setViewportSize({width,height:950});await page.goto(base+'papers/seed-vl');await page.locator('[data-vision-budget]').waitFor();await ready();
  await page.evaluate(v=>document.documentElement.classList.toggle('dark',v),dark);
  const header=await contrast('[data-vision-budget] header');assert(header.accent===(dark?'#82cfc4':'#276b67'),'dark selector fixed');assert(header.ratio>=4.5,'header contrast');
  await scroll('[data-vision-event]');await screenshot(`budget-miss-${width}-${dark?'dark':'light'}`);
  const miss=await contrast('[data-vision-budget] .seed-vision-verdict');assert(miss.ratio>=4.5,'miss contrast');
  await page.locator('[data-vision-align]').click();await scroll('[data-vision-budget] .seed-vision-verdict');await screenshot(`budget-hit-${width}-${dark?'dark':'light'}`);
  const hit=await contrast('[data-vision-budget] .seed-vision-verdict');assert(hit.ratio>=4.5,'hit contrast');
  rows.push({slug:'papers/seed-vl',width,dark,header,miss,hit});
  await page.goto(base+'papers/bagel');await page.locator('[data-bagel-mechanism]').waitFor();await ready();await page.evaluate(v=>document.documentElement.classList.toggle('dark',v),dark);
  await page.locator('[data-bagel-mode]').selectOption('video');await scroll('.seed-vision-matrix');await screenshot(`matrix-${width}-${dark?'dark':'light'}`);
  const allowed=await contrast('[data-bagel-mechanism] .seed-vision-verdict');assert(allowed.ratio>=4.5,'allowed contrast');
  let scrollCheck=null;
  if(width===390){const region=page.locator('[aria-label="14乘14注意力矩阵，可横向滚动"]');await region.focus();for(let i=0;i<8;i++)await region.press('ArrowRight');scrollCheck=await region.evaluate(e=>({left:e.scrollLeft,viewport:innerWidth,body:document.documentElement.scrollWidth}));assert(scrollCheck.left>0&&scrollCheck.body<=390,'matrix keyboard scroll');await screenshot(`matrix-right-${width}-${dark?'dark':'light'}`)}
  await scroll('[data-bagel-mechanism] h4');await screenshot(`flow-${width}-${dark?'dark':'light'}`);
  const current=await page.locator('[data-bagel-guided]').innerText();assert(current==='41','default guidance');
  await page.locator('[data-bagel-document]').focus();await page.locator('[data-bagel-document]').press('Space');assert(!await page.locator('[data-bagel-document]').isChecked(),'keyboard checkbox');
  assert((await page.locator('[data-bagel-visible]').innerText()).includes('无'),'cross sample text');
  rows.push({slug:'papers/bagel',width,dark,allowed,scrollCheck,keyboard_checkbox:true});
 }
 return {passed:true,visual_states:screenshots.length,contrast_cases:16,rows,screenshots};
}
