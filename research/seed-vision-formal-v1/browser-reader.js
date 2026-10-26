async page => {
 const assert=(v,m)=>{if(!v)throw Error(m)},origin='http://127.0.0.1:4225',base=origin+'/llm-from-zero/zh-cn/',queries=[],links=[],anchors=[];
 await page.setViewportSize({width:1365,height:900});await page.context().grantPermissions(['clipboard-read','clipboard-write'],{origin});
 await page.goto(base+'papers/seed-vl');await page.locator('[data-vision-budget]').waitFor();
 const block=page.locator('div[class*="language-"]').filter({hasText:'python -B run.py'}).first(),expected=await block.locator('pre code').innerText();
 await block.hover();await block.getByTitle('复制代码',{exact:true}).click();await page.waitForTimeout(200);
 const copied=(await page.evaluate(()=>navigator.clipboard.readText())).replace(/\r\n/g,'\n');assert(copied===expected||copied===expected+'\n','command copy');
 const waiting=page.waitForEvent('download');await page.getByRole('link',{name:'Seed视觉伴随包',exact:true}).click();const download=await waiting;
 await download.saveAs('output/playwright/seed-vision-formal-v1/downloaded-seed-vision.zip');assert(await download.failure()===null,'download');
 await page.getByRole('button',{name:'搜索教程',exact:true}).click();
 for(const [query,suffix] of [['Seed视觉路线','models/seed-vision'],['Seed1.5-VL带读','papers/seed-vl'],['BAGEL带读','papers/bagel']]){
  await page.getByRole('searchbox').fill('');await page.waitForFunction(()=>document.querySelectorAll('[role="option"]').length===0);await page.getByRole('searchbox').fill(query);
  await page.waitForFunction(suffix=>[...document.querySelectorAll('[role="option"] a')].some(a=>a.getAttribute('href')?.includes(suffix)),suffix);
  queries.push({query,options:await page.getByRole('option').getByRole('link').evaluateAll(xs=>xs.map(a=>({text:a.textContent,href:a.getAttribute('href')})))})
 }
 await page.getByRole('option').getByRole('link').filter({hasText:'BAGEL带读'}).first().click();await page.waitForURL(/papers\/bagel/);
 for(const [from,to] of [['papers/seed-vl','models/seed-vision'],['papers/bagel','models/seed-vision'],['models/seed-vision','labs/unified-multimodal#seed-vision-companion']]){
  await page.goto(base+from);await page.locator('.reading-toolbar').waitFor();const href='/llm-from-zero/zh-cn/'+to;await page.locator('.vp-doc a[href="'+href+'"], .related-reading a[href="'+href+'"]').first().click();await page.waitForURL(base+to);links.push({from,to});
 }
 for(const [from,name,id] of [['models/seed-vision','帧预算与短事件交互','vision-budget'],['models/seed-vision','BAGEL可见关系交互','bagel-mechanisms'],
  ['course/16-multimodal/video-time-evidence','Seed1.5-VL的帧预算与短事件示意','vision-budget'],['course/16-multimodal/unified-multimodal','BAGEL带读','bagel-mechanisms']]){
  await page.goto(base+from);await page.getByRole('link',{name,exact:true}).click();await page.waitForURL(new RegExp('#'+id+'$'));await page.locator('#'+id).waitFor();await page.waitForTimeout(700);
  const target=await page.evaluate(()=>{const id=decodeURIComponent(location.hash.slice(1)),e=document.getElementById(id);return {id,top:e?.getBoundingClientRect().top,scrollY}});
  assert(target.top>=0&&target.top<260,JSON.stringify({from,target}));anchors.push({from,...target});
 }
 await page.setViewportSize({width:390,height:844});await page.evaluate(()=>window.scrollTo({top:0,behavior:'instant'}));
 await page.getByRole('button',{name:'mobile navigation',exact:true}).click();await page.locator('#VPNavScreen').getByRole('link',{name:'我的阅读',exact:true}).click();await page.waitForURL(base+'reading');
 const library=await page.locator('.reading-library').innerText();for(const title of ['Seed视觉路线','Seed1.5-VL带读','BAGEL带读'])assert(library.includes(title),'favorite '+title);
 await page.goto(base+'papers/bagel');await page.getByRole('button',{name:'目录',exact:true}).click();await page.locator('#VPSidebarNav').waitFor();await page.waitForTimeout(200);
 assert((await page.locator('#VPSidebarNav').innerText()).includes('BAGEL带读'),'sidebar entry');await page.screenshot({path:'output/playwright/seed-vision-formal-v1/sidebar-390.png',animations:'disabled'});await page.keyboard.press('Escape');
 return {passed:true,code_copies:1,downloads:1,search_queries:queries,crosslinks:links,anchors,favorites:3,mobile_navigation:true,sidebar_entry:true};
}
