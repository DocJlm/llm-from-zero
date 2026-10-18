async page => {
  await page.reload();
  const raw=await (await page.request.get(page.url())).text();
  const ssr=[...raw.matchAll(/aria-labelledby="([^"]+)"/g)].map(m=>m[1]);
  const dom=await page.locator('.en-lab').evaluateAll(xs=>xs.map(e=>e.getAttribute('aria-labelledby')));
  if(JSON.stringify(ssr)!==JSON.stringify(dom)||dom.length!==6)throw new Error('SSR ID mismatch');
  await page.setViewportSize({width:390,height:844});
  await page.evaluate(()=>document.documentElement.classList.add('dark'));
  const c=page.locator('.en-lab[data-mode="citation"]');await c.getByRole('button',{name:'查看作者判读',exact:true}).click();
  const contrasts=await page.evaluate(()=>{
    const luminance=s=>{const v=s.match(/[\d.]+/g).slice(0,3).map(Number).map(x=>x/255).map(x=>x<=.04045?x/12.92:((x+.055)/1.055)**2.4);return .2126*v[0]+.7152*v[1]+.0722*v[2]};
    return [...document.querySelectorAll('.en-lab[data-mode="citation"] td,.en-lab[data-mode="citation"] button')].map(e=>{const s=getComputedStyle(e),a=luminance(s.color),b=luminance(s.backgroundColor);return {text:e.textContent,color:s.color,background:s.backgroundColor,contrast:(Math.max(a,b)+.05)/(Math.min(a,b)+.05)}});
  });
  if(!contrasts.every(x=>x.contrast>=4.5))throw new Error(JSON.stringify(contrasts));
  await c.screenshot({path:'research/evidence-notebook-preview-v1/screenshots/mobile-citation-dark-fixed.png'});
  await page.locator('.en-lab[data-mode="geometry"]').screenshot({path:'research/evidence-notebook-preview-v1/screenshots/mobile-geometry-dark-fixed.png'});
  const width=await page.evaluate(()=>({viewport:innerWidth,body:document.body.scrollWidth,doc:document.documentElement.scrollWidth}));
  if(width.body>width.viewport||width.doc>width.viewport)throw new Error('horizontal overflow');
  await page.evaluate(()=>document.documentElement.classList.remove('dark'));
  return {passed:true,final_source_SSR_ids_match:true,ids:dom,dark_text_contrasts:contrasts,width,scope:'targeted final CSS and SSR check'};
}
