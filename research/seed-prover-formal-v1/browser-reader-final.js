async page => {
 const assert=(v,m)=>{if(!v)throw Error(m)},origin='http://127.0.0.1:4224',base=origin+'/llm-from-zero/zh-cn/',queries=[],links=[];
 await page.setViewportSize({width:1365,height:900});await page.context().grantPermissions(['clipboard-read','clipboard-write'],{origin});
 await page.goto(base+'papers/seed-prover');await page.locator('[data-proof-budget]').waitFor();
 const block=page.locator('div[class*="language-"]').first(),expected=await block.locator('pre code').innerText();await block.hover();await block.getByTitle('复制代码',{exact:true}).click();await page.waitForTimeout(250);
 const copied=(await page.evaluate(()=>navigator.clipboard.readText())).replace(/\r\n/g,'\n');assert(copied===expected||copied===expected+'\n','code copy');
 const wait=page.waitForEvent('download');await page.getByRole('link',{name:'有限证明与搜索预算伴随包',exact:true}).click();const download=await wait;
 await download.saveAs('output/playwright/seed-prover-formal-v1/downloaded-proof-search-final.zip');assert(await download.failure()===null,'download');
 await page.getByRole('button',{name:'搜索教程',exact:true}).click();
 for(const [query,suffix] of [['Seed形式数学路线','models/seed-formal-math'],['Seed-Prover带读','papers/seed-prover'],['Seed-Prover1.5带读','papers/seed-prover-15']]){
  await page.getByRole('searchbox').fill('');await page.waitForFunction(()=>document.querySelectorAll('[role="option"]').length===0);await page.getByRole('searchbox').fill(query);
  await page.waitForFunction(suffix=>[...document.querySelectorAll('[role="option"] a')].some(a=>a.getAttribute('href')?.includes(suffix)),suffix);
  queries.push({query,options:await page.getByRole('option').getByRole('link').evaluateAll(xs=>xs.map(a=>({text:a.textContent,href:a.getAttribute('href')})))})
 }
 await page.getByRole('option').getByRole('link').filter({hasText:'Seed-Prover1.5带读'}).first().click();await page.waitForURL(/papers\/seed-prover-15/);
 for(const [from,to] of [['papers/seed-prover','models/seed-formal-math'],['papers/seed-prover-15','papers/seed-prover'],['models/seed-formal-math','papers/seed-prover-15']]){
  await page.goto(base+from);await page.locator('.reading-toolbar').waitFor();await page.locator('.vp-doc a[href="/llm-from-zero/zh-cn/'+to+'"]').first().click();await page.waitForURL(base+to);links.push({from,to})
 }
 const anchors=[];
 for(const [name,id] of [['证明依赖检查','proof-dependencies'],['跨子目标的预算账本','proof-budget']]){
  await page.goto(base+'models/seed-formal-math');await page.getByRole('link',{name,exact:true}).click();await page.waitForURL(new RegExp('#'+id+'$'));await page.locator('#'+id).waitFor();
  const target=await page.evaluate(()=>({id:decodeURIComponent(location.hash.slice(1)),exists:!!document.getElementById(decodeURIComponent(location.hash.slice(1)))}));assert(target.exists,'anchor');anchors.push(target);
 }
 for(const [slug,name,id] of [['course/11-reinforcement/answer-verifiers','证明依赖与缓存检查','proof-dependencies'],['course/11-reinforcement/test-time-compute','跨子目标的根预算账本','proof-budget']]){
  await page.goto(base+slug);await page.getByRole('link',{name,exact:true}).click();await page.waitForURL(new RegExp('#'+id+'$'));await page.locator('#'+id).waitFor();links.push({from:slug,to:page.url()});
 }
 await page.setViewportSize({width:390,height:844});await page.evaluate(()=>window.scrollTo({top:0,behavior:'instant'}));await page.getByRole('button',{name:'mobile navigation',exact:true}).click();await page.locator('#VPNavScreen').getByRole('link',{name:'我的阅读',exact:true}).click();await page.waitForURL(base+'reading');
 const library=await page.locator('.reading-library').innerText();for(const title of ['Seed形式数学路线','Seed-Prover带读','Seed-Prover1.5带读'])assert(library.includes(title),'favorite '+title);
 await page.goto(base+'papers/seed-prover');await page.getByRole('button',{name:'目录',exact:true}).click();await page.locator('#VPSidebarNav').waitFor();await page.waitForTimeout(300);
 assert((await page.locator('#VPSidebarNav').innerText()).includes('Seed-Prover'),'sidebar entry');await page.screenshot({path:'output/playwright/seed-prover-formal-v1/final-sidebar-390.png',animations:'disabled'});await page.keyboard.press('Escape');
 return {passed:true,code_copies:1,downloads:1,search_queries:queries,crosslinks:links,anchors,favorites:3,mobile_navigation:true,sidebar_entry:true};
}
