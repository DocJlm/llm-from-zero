async page => {
 const assert=(ok,m)=>{if(!ok)throw Error(m)},base='http://127.0.0.1:4234/llm-from-zero/zh-cn/';
 const paths=["models/mistral-general-models"],rows=[],screenshots=[];
 const ready=async()=>{await page.waitForFunction(()=>!!document.querySelector('#app')?.__vue_app__);await page.locator('.reading-toolbar').waitFor();await page.locator('.vp-doc h1').waitFor();await page.waitForTimeout(350)};
 for(const slug of paths){
  await page.goto(base+slug);await ready();if(slug==='labs/revision-ledger')await page.locator('[data-revision-ledger]').waitFor();if(slug==='models/mistral-general-models')await page.locator('[data-mistral-resource]').waitFor();
  if(await page.getByRole('button',{name:'收藏本篇',exact:true}).count())await page.getByRole('button',{name:'收藏本篇',exact:true}).click();
  await page.reload();await ready();await page.getByRole('button',{name:'已收藏',exact:true}).waitFor();
  const answers=page.locator('.check-question');assert(await answers.count()===6,'six answers '+slug);
  for(const d of await answers.all()){await d.locator('summary').click();assert(await d.getAttribute('open')!==null,'answer opens')}
  await page.getByRole('button',{name:'阅读设置',exact:true}).click();const size=page.locator('#reading-preferences input[min="16"]');await size.focus();await size.press('End');await page.keyboard.press('Escape');
  for(const width of [320,390,768,1365])for(const dark of [false,true]){
   await page.setViewportSize({width,height:900});await page.evaluate(v=>document.documentElement.classList.toggle('dark',v),dark);
   await page.evaluate(()=>{const e=document.querySelector('[data-revision-ledger], [data-mistral-resource]');window.scrollTo({top:e?e.getBoundingClientRect().top+scrollY-105:0,behavior:'instant'})});
   await page.waitForTimeout(350);
   const metrics=await page.evaluate(()=>({observedDark:document.documentElement.classList.contains('dark'),viewport:innerWidth,document:document.documentElement.scrollWidth,body:document.body.scrollWidth,
    font:getComputedStyle(document.documentElement).getPropertyValue('--ev-doc-font-size'),
    widgets:[...document.querySelectorAll('.mg-lab')].map(e=>({width:e.getBoundingClientRect().width,scroll:e.scrollWidth,font:getComputedStyle(e).fontSize})),
    formulas:[...document.querySelectorAll('.katex-display')].map(e=>({width:e.getBoundingClientRect().width,scroll:e.scrollWidth,height:e.getBoundingClientRect().height,error:!!e.querySelector('.katex-error')}))}));
   assert(metrics.observedDark===dark,'theme applied');assert(metrics.document<=width+1&&metrics.body<=width+1,JSON.stringify({slug,width,dark,metrics}));
   assert(metrics.widgets.every(x=>x.scroll<=x.width+1),'widget overflow '+slug);assert(metrics.font.trim()==='22px','large font');assert(metrics.widgets.every(x=>x.font==='22px'),'widget inherits reader font');assert(metrics.formulas.every(x=>x.height>0&&!x.error),'formula render');
   const file=`output/playwright/mistral-general-formal-v1/production-v2/layout-final/${slug.replace('/','-')}-${width}-${dark?'dark':'light'}.png`;
   await page.screenshot({path:file,animations:'disabled'});screenshots.push(file);rows.push({slug,width,dark,metrics});
  }
  for(const d of await answers.all())await d.locator('summary').click();await page.setViewportSize({width:390,height:844});
  await page.evaluate(()=>{const e=[...document.querySelectorAll('.vp-doc h2')].at(-1);window.scrollTo(0,e.getBoundingClientRect().top+scrollY+20)});await page.waitForTimeout(800);
  const before=await page.evaluate(()=>({scrollY,bookmark:JSON.parse(localStorage.getItem('llm0-reading-bookmark:'+location.pathname)||'null')}));assert(before.bookmark?.scrollY>0,'bookmark stored');
  await page.reload();await ready();await page.waitForTimeout(800);const after=await page.evaluate(()=>({scrollY,bookmark:JSON.parse(localStorage.getItem('llm0-reading-bookmark:'+location.pathname)||'null')}));
  assert(Math.abs(after.scrollY-before.bookmark.scrollY)<5,JSON.stringify({slug,before,after}));rows.push({slug,progressBefore:before,progressAfter:after});
 }
 return {passed:true,layout_combinations:8,large_font:22,answers_opened:6,bookmarks_restored:1,rows,screenshots,audit:page.__mistralGeneralAudit};
}
