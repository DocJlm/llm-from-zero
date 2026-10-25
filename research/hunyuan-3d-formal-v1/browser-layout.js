async page => {
 const assert=(ok,msg)=>{if(!ok)throw Error(msg)},base='http://127.0.0.1:4214/llm-from-zero/zh-cn/';
 const paths=['models/hunyuan-3d','papers/hunyuan3d1','papers/hunyuan3d2','papers/hunyuan3d21','papers/hunyuan3d25','labs/star-surface'],rows=[],screenshots=[];
 if(!page.__starAudit){page.__starAudit={errors:[],console:[],failed:[],badResponses:[]};page.on('pageerror',e=>page.__starAudit.errors.push(String(e)));page.on('console',m=>{if(m.type()==='error')page.__starAudit.console.push(m.text())});page.on('requestfailed',r=>page.__starAudit.failed.push({url:r.url(),failure:r.failure()}));page.on('response',r=>{if(r.status()>=400)page.__starAudit.badResponses.push({url:r.url(),status:r.status()})})}
 for(const slug of paths){
  await page.goto(base+slug);await page.locator('.reading-toolbar').waitFor();if(await page.locator('[data-surface-evidence]').count())await page.locator('[data-control="asset-variant"]').waitFor();
  if(await page.getByRole('button',{name:'收藏本篇',exact:true}).count())await page.getByRole('button',{name:'收藏本篇',exact:true}).click();await page.reload();await page.getByRole('button',{name:'已收藏',exact:true}).waitFor();if(await page.locator('[data-surface-evidence]').count())await page.locator('[data-control="asset-variant"]').waitFor();
  const answers=page.locator('.check-question');assert(await answers.count()===6,'six answers');for(const detail of await answers.all()){if(await detail.getAttribute('open')===null)await detail.locator('summary').click();assert(await detail.getAttribute('open')!==null,'open answer')}
  await page.getByRole('button',{name:'阅读设置',exact:true}).click();await page.locator('#reading-preferences input[min="16"]').fill('22');await page.keyboard.press('Escape');
  for(const width of [320,390,768,1365])for(const dark of [false,true]){
   await page.setViewportSize({width,height:900});await page.evaluate(value=>document.documentElement.classList.toggle('dark',value),dark);await page.locator('[data-shared-material],[data-surface-evidence]').first().scrollIntoViewIfNeeded();
   const metrics=await page.evaluate(()=>({viewport:innerWidth,document:document.documentElement.scrollWidth,body:document.body.scrollWidth,font:getComputedStyle(document.documentElement).getPropertyValue('--ev-doc-font-size'),widgets:[...document.querySelectorAll('[data-shared-material],[data-surface-evidence]')].map(e=>({width:e.getBoundingClientRect().width,scroll:e.scrollWidth})),formulas:[...document.querySelectorAll('.katex-display')].map(e=>({width:e.getBoundingClientRect().width,scroll:e.scrollWidth,height:e.getBoundingClientRect().height,error:!!e.querySelector('.katex-error')}))}));
   assert(metrics.document<=width+1&&metrics.body<=width+1,JSON.stringify({slug,width,dark,metrics}));assert(metrics.widgets.every(x=>x.scroll<=x.width+1),'widget overflow '+slug);assert(metrics.font.trim()==='22px','large text setting');assert(metrics.formulas.every(x=>x.height>0&&!x.error),'formula render');
   const file=`output/playwright/hunyuan-3d-formal/${slug.replace('/','-')}-${width}-${dark?'dark':'light'}.png`;await page.screenshot({path:file,animations:'disabled'});screenshots.push(file);rows.push({slug,width,dark,metrics});
  }
  // Compare with the saved value from before reload, not a post-reload overwrite.
  for(const detail of await answers.all())if(await detail.getAttribute('open')!==null)await detail.locator('summary').click();
  await page.setViewportSize({width:390,height:844});await page.evaluate(()=>{const heading=[...document.querySelectorAll('.vp-doc h2')].at(-1);window.scrollTo(0,heading.getBoundingClientRect().top+scrollY+20)});await page.waitForTimeout(800);
  const before=await page.evaluate(()=>({scrollY,bookmark:JSON.parse(localStorage.getItem('llm0-reading-bookmark:'+location.pathname)||'null')}));assert(before.bookmark?.scrollY>0,'bookmark stored');await page.reload();await page.locator('.reading-toolbar').waitFor();if(await page.locator('[data-surface-evidence]').count())await page.locator('[data-control="asset-variant"]').waitFor();await page.waitForTimeout(800);
  const after=await page.evaluate(()=>({scrollY,bookmark:JSON.parse(localStorage.getItem('llm0-reading-bookmark:'+location.pathname)||'null')}));assert(Math.abs(after.scrollY-before.bookmark.scrollY)<5,JSON.stringify({slug,before,after}));rows.push({slug,progressBefore:before,progressAfter:after,restored_original_saved_position:true});
 }
 return {passed:true,layout_combinations:48,large_font:22,answers_opened:36,original_bookmark_restorations:6,rows,screenshots,errors:page.__starAudit};
}
