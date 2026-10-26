async page => {
 const assert=(x,m)=>{if(!x)throw Error(m)},base='http://127.0.0.1:4223/llm-from-zero/zh-cn/',shots=[],rows=[];
 await page.goto(base+'papers/cola');await page.locator('[data-cola-block]').waitFor();
 await page.getByRole('button',{name:'阅读设置',exact:true}).click();const size=page.locator('#reading-preferences input[min="16"]');await size.focus();await size.press('End');await page.keyboard.press('Escape');
 for(const width of [320,390,768,1365])for(const dark of [false,true]){
  await page.setViewportSize({width,height:900});await page.evaluate(v=>document.documentElement.classList.toggle('dark',v),dark);
  const widget=page.locator('[data-cola-block]');await widget.getByRole('button',{name:'第二个新词就是EOS',exact:true}).click();for(let i=0;i<6;i++)await widget.getByRole('button',{name:'下一步',exact:true}).click();
  for(const [name,element] of [['block',widget],['block-ledger',widget.locator('.cola-stats')],['probability-results',page.locator('[data-cola-probability] .cola-stats')]]){
   await element.evaluate(e=>window.scrollTo({top:e.getBoundingClientRect().top+scrollY-110,behavior:'instant'}));await page.waitForTimeout(250);
   const file=`output/playwright/cola-formal-v1/${name}-v2-${width}-${dark?'dark':'light'}.png`;await page.screenshot({path:file,animations:'disabled'});shots.push(file);
  }
  const m=await widget.evaluate(e=>({width:e.getBoundingClientRect().width,scroll:e.scrollWidth,root:document.documentElement.scrollWidth}));assert(m.root<=width+1&&m.scroll<=m.width+1,'block overflow');rows.push({width,dark,metrics:m});
 }
 const tables=[];await page.setViewportSize({width:320,height:900});
 for(const slug of ['papers/cola','models/seed-continuous']){
  await page.setViewportSize({width:320,height:900});
  await page.goto(base+slug);await page.locator('.reading-toolbar').waitFor();
  for(const table of await page.locator('.vp-doc table').all()){
   const x=await table.evaluate(e=>{let s=e;while(s&&!(s.scrollWidth>s.clientWidth+1&&['auto','scroll'].includes(getComputedStyle(s).overflowX)))s=s.parentElement;if(s){s.scrollLeft=s.scrollWidth;return {max:s.scrollWidth-s.clientWidth,moved:s.scrollLeft,root:document.documentElement.scrollWidth}}return {max:0,moved:0,root:document.documentElement.scrollWidth}});assert(x.root<=321&&(x.max===0||x.moved>0),'table scroll');tables.push({slug,...x})
  }
  const section=page.locator('.vp-doc h2').filter({hasText:slug.startsWith('models')?'成绩表里的分母':'论文与公开成绩'});
  for(const width of [320,1365]){
   await page.setViewportSize({width,height:900});await section.evaluate(e=>window.scrollTo({top:e.getBoundingClientRect().top+scrollY-110,behavior:'instant'}));await page.waitForTimeout(250);const file=`output/playwright/cola-formal-v1/${slug.replace('/','-')}-evidence-v2-${width}.png`;await page.screenshot({path:file,animations:'disabled'});shots.push(file)
  }
 }
 await page.getByRole('button',{name:'阅读设置',exact:true}).click();await page.getByRole('button',{name:'恢复默认',exact:true}).click();await page.keyboard.press('Escape');
 return {passed:true,block_layouts:8,extra_screenshots:shots.length,rows,tables,screenshots:shots,audit:page.__colaAudit};
}
