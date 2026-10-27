async page => {
 const assert=(v,m)=>{if(!v)throw Error(m)},origin='http://127.0.0.1:4231',base=origin+'/llm-from-zero/zh-cn/',queries=[],links=[],anchors=[];
 await page.setViewportSize({width:1365,height:900});await page.context().grantPermissions(['clipboard-read','clipboard-write'],{origin});
 await page.goto(base+'models/mistral-early');await page.locator('.reading-toolbar').waitFor();
 const block=page.locator('.vp-doc div[class*="language-"]').first(),expected=await block.locator('pre code').innerText();await block.hover();await block.getByTitle('复制代码',{exact:true}).click();await page.waitForTimeout(200);
 const copied=(await page.evaluate(()=>navigator.clipboard.readText())).replace(/\r\n/g,'\n');assert(copied===expected||copied===expected+'\n','code copy');
 const waiting=page.waitForEvent('download');await page.getByRole('link',{name:'抽屉标签CPU包',exact:true}).click();const download=await waiting;await download.saveAs('output/playwright/mistral-early-formal-v1/downloaded-label-window-v1.zip');assert(await download.failure()===null,'download');
 await page.getByRole('button',{name:'搜索教程',exact:true}).click();
 for(const [query,suffix] of [['Mistral早期路线','models/mistral-early'],['Mistral7B带读','papers/mistral-7b'],['Mixtral带读','papers/mixtral'],['抽屉标签实验','labs/label-window']]){
  await page.getByRole('searchbox').fill('');await page.waitForFunction(()=>document.querySelectorAll('[role="option"]').length===0);await page.getByRole('searchbox').fill(query);
  await page.waitForFunction(suffix=>[...document.querySelectorAll('[role="option"] a')].some(a=>a.getAttribute('href')?.includes(suffix)),suffix);
  queries.push({query,options:await page.getByRole('option').getByRole('link').evaluateAll(xs=>xs.map(a=>({text:a.textContent,href:a.getAttribute('href')})))});
 }
 await page.getByRole('option').getByRole('link').filter({hasText:'抽屉标签实验'}).first().click();await page.waitForURL(/labs\/label-window/);
 for(const [from,to] of [['course/06-transformer/causal-attention','papers/mistral-7b'],['course/09-modern-architectures/mixture-of-experts','papers/mixtral'],['course/13-inference-deployment/kv-cache','labs/label-window'],['models/mistral-early','papers/mistral-7b'],['papers/mistral-7b','papers/mixtral'],['papers/mixtral','labs/label-window'],['labs/label-window','models/mistral-early']]){
  await page.goto(base+from);await page.locator('.reading-toolbar').waitFor();await page.waitForLoadState('networkidle');const href='/llm-from-zero/zh-cn/'+to;await page.locator('a[href="'+href+'"]').filter({visible:true}).first().click();await page.waitForURL(base+to);await page.waitForLoadState('networkidle');links.push({from,to});
 }
 for(const id of ['mistral-window','mistral-router']){
  await page.goto(base+'labs/label-window');await page.waitForLoadState('networkidle');await page.locator('.vp-doc a[href$="#'+id+'"]').click();await page.waitForURL(new RegExp('#'+id+'$'));await page.locator('#'+id).waitFor({state:'attached'});await page.waitForTimeout(700);
  const target=await page.evaluate(()=>{const e=document.getElementById(location.hash.slice(1));return {top:e.getBoundingClientRect().top,scrollY}});assert(target.top>=0&&target.top<280,JSON.stringify({id,target}));anchors.push({id,...target});
 }
 await page.setViewportSize({width:390,height:844});await page.evaluate(()=>window.scrollTo({top:0,behavior:'instant'}));
 await page.getByRole('button',{name:'mobile navigation',exact:true}).click();await page.locator('#VPNavScreen').getByRole('link',{name:'我的阅读',exact:true}).click();await page.waitForURL(base+'reading');
 const library=await page.locator('.reading-library').innerText();for(const title of ['Mistral早期路线','Mistral7B带读','Mixtral带读','抽屉标签实验'])assert(library.includes(title),'favorite '+title);
 await page.goto(base+'papers/mixtral');await page.getByRole('button',{name:'目录',exact:true}).click();await page.locator('#VPSidebarNav').waitFor();assert((await page.locator('#VPSidebarNav').innerText()).includes('Mixtral带读'),'sidebar');
 await page.screenshot({path:'output/playwright/mistral-early-formal-v1/sidebar-390.png',animations:'disabled'});await page.keyboard.press('Escape');
 return {passed:true,search_queries:queries,crosslinks:links,anchors,favorites:4,code_copies:1,downloads:1,mobile_navigation:true,sidebar_entry:true,audit:page.__mistralAudit};
}
