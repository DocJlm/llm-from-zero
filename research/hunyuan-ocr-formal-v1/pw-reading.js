async page => {
 const slugs=['models/hunyuan-ocr','papers/hunyuan-ocr10','papers/hunyuan-ocr15','labs/faithful-cells'],ids=['model-hunyuan-ocr','paper-hunyuan-ocr10','paper-hunyuan-ocr15','lab-faithful-cells'],rows=[],screenshots=[];
 for(const [index,slug] of slugs.entries()){
  await page.setViewportSize({width:1365,height:1000});await page.emulateMedia({colorScheme:'light',reducedMotion:'reduce'});await page.goto('http://127.0.0.1:4210/llm-from-zero/zh-cn/'+slug);await page.locator('.vp-doc h1').waitFor();
  await page.getByRole('button',{name:'阅读设置',exact:true}).click();const font=page.getByRole('slider',{name:/^字号/});await font.focus();await font.press('End');
  await page.waitForFunction(()=>parseFloat(getComputedStyle(document.querySelector('.vp-doc p')).fontSize)===22);await page.keyboard.press('Escape');
  if(!await page.getByRole('button',{name:'阅读设置',exact:true}).evaluate(e=>e===document.activeElement))throw Error('Settings focus not restored');
  const layouts=[];
  for(const width of [320,390]){
   await page.setViewportSize({width,height:844});await page.locator('.vp-doc h2').first().evaluate(e=>scrollTo({top:e.getBoundingClientRect().top+scrollY-140,behavior:'instant'}));await page.waitForTimeout(350);
   const row=await page.evaluate(()=>({width:innerWidth,font:getComputedStyle(document.querySelector('.vp-doc p')).fontSize,client:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth}));
   if(row.scroll>row.client+1||row.font!=='22px')throw Error('Large font '+JSON.stringify(row));layouts.push(row);
   if(width===320){const file='output/playwright/hunyuan-ocr-formal/'+slug.replace('/','-')+'-font22-v1.png';await page.screenshot({path:file,animations:'disabled'});screenshots.push(file)}
  }
  await page.setViewportSize({width:1365,height:1000});await page.getByRole('button',{name:'阅读设置',exact:true}).click();await page.getByRole('button',{name:'恢复默认',exact:true}).click();await page.keyboard.press('Escape');
  if(await page.getByRole('button',{name:'收藏本篇',exact:true}).count())await page.getByRole('button',{name:'收藏本篇',exact:true}).click();
  await page.waitForFunction(id=>JSON.parse(localStorage.getItem('llm0-favorites-v1')||'[]').includes(id),ids[index]);
  await page.waitForFunction(()=>document.fonts.status==='loaded');await page.waitForTimeout(350);
  const target=await page.evaluate(()=>{const y=Math.round(Math.min(4500,(document.documentElement.scrollHeight-innerHeight)*.6));scrollTo({top:y,behavior:'instant'});return y});
  await page.waitForFunction(y=>{const b=JSON.parse(localStorage.getItem('llm0-reading-bookmark:'+location.pathname)||'null');return b&&Math.abs(b.scrollY-y)<30&&b.progress>0&&b.section.length>0},target);
  const before=await page.evaluate(()=>JSON.parse(localStorage.getItem('llm0-reading-bookmark:'+location.pathname)));await page.reload();
  await page.waitForFunction(y=>Math.abs(scrollY-y)<50,before.scrollY);await page.waitForTimeout(350);
  const after=await page.evaluate(()=>({scrollY,bookmark:JSON.parse(localStorage.getItem('llm0-reading-bookmark:'+location.pathname))}));
  if(after.bookmark.progress<=0||Math.abs(after.bookmark.progress-before.progress)>2)throw Error('Progress restore');
  await page.getByRole('button',{name:/按回车回到顶部/}).press('Enter');await page.waitForFunction(()=>scrollY<10);
  rows.push({slug,id:ids[index],layouts,before,after,keyboard_top:true,settings_focus_restored:true});
 }
 await page.getByRole('link',{name:'我的阅读',exact:true}).click();await page.locator('.reading-library').waitFor();const saved=await page.locator('.saved-item').allTextContents();
 if(!['混元文字视觉','带读HunyuanOCR1.0','带读HunyuanOCR1.5','Lab150'].every(k=>saved.some(s=>s.includes(k))))throw Error('Favorites not in library');
 const file='output/playwright/hunyuan-ocr-formal/reading-library-v1.png';await page.screenshot({path:file,animations:'disabled'});screenshots.push(file);
 return {passed:true,restored:rows.length,largeFontLayouts:rows.reduce((n,r)=>n+r.layouts.length,0),rows,saved,screenshots};
}
