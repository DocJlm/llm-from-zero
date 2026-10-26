async page => {
 const assert=(v,m)=>{if(!v)throw Error(m)},origin='http://127.0.0.1:4226',base=origin+'/llm-from-zero/zh-cn/',queries=[],links=[],anchors=[];
 await page.setViewportSize({width:1365,height:900});await page.context().grantPermissions(['clipboard-read','clipboard-write'],{origin});
 await page.goto(base+'models/seed-image');await page.locator('.reading-toolbar').waitFor();
 const block=page.locator('div[class*="language-"]').filter({hasText:'python -B run.py'}).first(),expected=await block.locator('pre code').innerText();
 await block.hover();await block.getByTitle('复制代码',{exact:true}).click();await page.waitForTimeout(200);
 const copied=(await page.evaluate(()=>navigator.clipboard.readText())).replace(/\r\n/g,'\n');assert(copied===expected||copied===expected+'\n','command copy');
 const waiting=page.waitForEvent('download');await page.getByRole('link',{name:'Seed图像原创伴随包',exact:true}).click();const download=await waiting;
 await download.saveAs('output/playwright/seed-image-formal-v1/downloaded-seed-image-v2.zip');assert(await download.failure()===null,'download');
 await page.getByRole('button',{name:'搜索教程',exact:true}).click();
 for(const [query,suffix] of [['Seed图像路线','models/seed-image'],['Seedream带读','papers/seedream'],['SeedEdit带读','papers/seededit'],['RewardDance带读','papers/rewarddance'],['Hyper-BAGEL带读','papers/hyper-bagel']]){
  await page.getByRole('searchbox').fill('');await page.waitForFunction(()=>document.querySelectorAll('[role="option"]').length===0);await page.getByRole('searchbox').fill(query);
  await page.waitForFunction(suffix=>[...document.querySelectorAll('[role="option"] a')].some(a=>a.getAttribute('href')?.includes(suffix)),suffix);
  queries.push({query,options:await page.getByRole('option').getByRole('link').evaluateAll(xs=>xs.map(a=>({text:a.textContent,href:a.getAttribute('href')})))})
 }
 await page.getByRole('option').getByRole('link').filter({hasText:'Hyper-BAGEL带读'}).first().click();await page.waitForURL(/papers\/hyper-bagel/);
 for(const [from,to] of [['models/seed-vision','models/seed-image'],['papers/bagel','papers/hyper-bagel'],['labs/unified-multimodal','papers/rewarddance'],['papers/seedream','papers/seededit'],['papers/seededit','labs/preserve-edits']]){
  await page.goto(base+from);await page.locator('.reading-toolbar').waitFor();const href='/llm-from-zero/zh-cn/'+to;await page.locator('.vp-doc a[href="'+href+'"], .related-reading a[href="'+href+'"]').first().click();await page.waitForURL(base+to);links.push({from,to});
 }
 for(const [from,name,id] of [['models/seed-image','奖励口径交互','reward-contract'],['models/seed-image','Hyper-BAGEL带读','acceleration-contract'],['models/seed-image','Lab151','seed-image-companion']]){
  await page.goto(base+from);
  if(id==='seed-image-companion')await page.locator('.vp-doc a[href$="labs/preserve-edits#seed-image-companion"]').click();
  else await page.getByRole('link',{name,exact:true}).click();
  await page.waitForURL(new RegExp('#'+id+'$'));await page.locator('#'+id).waitFor({state:'attached'});await page.waitForTimeout(700);
  const target=await page.evaluate(()=>{const e=document.getElementById(decodeURIComponent(location.hash.slice(1)));return {top:e?.getBoundingClientRect().top,scrollY}});
  assert(target.top>=0&&target.top<280,JSON.stringify({id,target}));anchors.push({from,id,...target});
 }
 await page.setViewportSize({width:390,height:844});await page.evaluate(()=>window.scrollTo({top:0,behavior:'instant'}));
 await page.getByRole('button',{name:'mobile navigation',exact:true}).click();await page.locator('#VPNavScreen').getByRole('link',{name:'我的阅读',exact:true}).click();await page.waitForURL(base+'reading');
 const library=await page.locator('.reading-library').innerText();for(const title of ['Seed图像路线','Seedream带读','SeedEdit带读','RewardDance带读','Hyper-BAGEL带读'])assert(library.includes(title),'favorite '+title);
 await page.goto(base+'papers/hyper-bagel');await page.getByRole('button',{name:'目录',exact:true}).click();await page.locator('#VPSidebarNav').waitFor();
 assert((await page.locator('#VPSidebarNav').innerText()).includes('Hyper-BAGEL带读'),'sidebar entry');await page.screenshot({path:'output/playwright/seed-image-formal-v1/sidebar-390.png',animations:'disabled'});await page.keyboard.press('Escape');
 return {passed:true,code_copies:1,downloads:1,search_queries:queries,crosslinks:links,anchors,favorites:5,mobile_navigation:true,sidebar_entry:true,audit:page.__seedImageAudit};
}
