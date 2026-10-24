async page => {
 if(!page.__videoAudit){page.__videoAudit={errors:[],console:[],failed:[]};page.on('pageerror',e=>page.__videoAudit.errors.push(String(e)));page.on('console',m=>{if(m.type()==='error')page.__videoAudit.console.push(m.text())});page.on('requestfailed',r=>page.__videoAudit.failed.push({url:r.url(),failure:r.failure()}));}
 const base='http://127.0.0.1:4212/llm-from-zero/zh-cn/',pages=['models/hunyuan-video','papers/hunyuan-video','papers/hunyuan-video15','labs/turning-boat'],rows=[],screenshots=[];
 const assert=(ok,msg)=>{if(!ok)throw Error(msg)};
 for(const slug of pages){await page.goto(base+slug);await page.locator('.reading-toolbar').waitFor();
  const answers=page.locator('.check-question');assert(await answers.count()===6,'answers');for(let i=0;i<6;i++){await answers.nth(i).locator('summary').click();assert(await answers.nth(i).getAttribute('open')!==null,'answer opened')}
  if(slug.startsWith('labs')){await page.locator('#full-design summary').click();assert(await page.locator('#full-design h3').count()===9,'nine design sections')}
  const formulas=await page.locator('.katex-display').evaluateAll(xs=>xs.map(e=>({width:e.getBoundingClientRect().width,height:e.getBoundingClientRect().height,error:!!e.querySelector('.katex-error')})));assert(formulas.every(x=>x.width>0&&x.height>0&&!x.error),'rendered formula');
  if(await page.getByRole('button',{name:'收藏本篇',exact:true}).count())await page.getByRole('button',{name:'收藏本篇',exact:true}).click();await page.reload();await page.getByRole('button',{name:'已收藏',exact:true}).waitFor();
  await page.getByRole('button',{name:'阅读设置',exact:true}).click();await page.locator('#reading-preferences input[min="16"]').fill('22');await page.keyboard.press('Escape');
  for(const width of [320,390,768,1365])for(const dark of [false,true]){
    await page.setViewportSize({width,height:900});await page.evaluate(d=>document.documentElement.classList.toggle('dark',d),dark);
    const widget=page.locator('[data-video-condition],[data-video-sparse]').first();await widget.scrollIntoViewIfNeeded();
    const metrics=await page.evaluate(()=>({viewport:innerWidth,document:document.documentElement.scrollWidth,body:document.body.scrollWidth,font:getComputedStyle(document.documentElement).getPropertyValue('--ev-doc-font-size'),widgets:[...document.querySelectorAll('[data-video-condition],[data-video-sparse]')].map(e=>({width:e.getBoundingClientRect().width,scroll:e.scrollWidth}))}));assert(metrics.document<=width+1&&metrics.body<=width+1,JSON.stringify({slug,width,dark,metrics}));assert(metrics.font.trim()==='22px','large font');
    const file=`output/playwright/hunyuan-video-formal/${slug.replace('/','-')}-${width}-${dark?'dark':'light'}.png`;await page.screenshot({path:file,animations:'disabled'});screenshots.push(file);rows.push({slug,width,dark,metrics,formulas});
  }
  await page.setViewportSize({width:390,height:844});await page.evaluate(()=>window.scrollTo(0,document.documentElement.scrollHeight*.55));await page.waitForTimeout(700);await page.reload();await page.waitForTimeout(700);
  const progress=await page.evaluate(()=>({scrollY,bookmark:JSON.parse(localStorage.getItem('llm0-reading-bookmark:'+location.pathname)||'null'),storage:Object.fromEntries(Object.entries(localStorage).filter(([k])=>/reading|bookmark|progress|favorite/.test(k)))}));assert(progress.bookmark?.scrollY>0&&progress.scrollY>0&&Math.abs(progress.scrollY-progress.bookmark.scrollY)<5,'progress restored '+slug);rows.push({slug,progress});
 }
 return {passed:true,layout_combinations:32,large_font:22,answers_opened:24,design_sections:9,rows,screenshots,errors:page.__videoAudit};
}
