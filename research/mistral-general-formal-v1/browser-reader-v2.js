async page => {
 const assert=(v,m)=>{if(!v)throw Error(m)},origin='http://127.0.0.1:4234',base=origin+'/llm-from-zero/zh-cn/',queries=[],links=[],anchors=[];
 await page.setViewportSize({width:1365,height:900});await page.context().grantPermissions(['clipboard-read','clipboard-write'],{origin});
 await page.goto(base+'labs/revision-ledger');await page.locator('.reading-toolbar').waitFor();await page.waitForLoadState('networkidle');await page.waitForTimeout(1100);
 const block=page.locator('.vp-doc div[class*="language-"]').first(),expected=await block.locator('pre code').innerText();await block.hover();await block.getByTitle('复制代码',{exact:true}).click();await page.waitForTimeout(200);
 const copied=(await page.evaluate(()=>navigator.clipboard.readText())).replace(/\r\n/g,'\n');assert(copied===expected||copied===expected+'\n','copy');
 const waiting=page.waitForEvent('download');await page.getByRole('link',{name:'修订单CPU包',exact:true}).click();const download=await waiting;await download.saveAs('output/playwright/mistral-general-formal-v1/production-v2/downloaded-revision-ledger-v1.zip');assert(await download.failure()===null,'download');
 await page.getByRole('button',{name:'搜索教程',exact:true}).click();
 for(const [query,suffix] of [['Mistral通用路线','models/mistral-general-models'],['Mistral通用原文','papers/mistral-general'],['修订单实验','labs/revision-ledger'],['391666176','models/mistral-general-models'],['1284','labs/revision-ledger']]){
  await page.getByRole('searchbox').fill('');await page.waitForFunction(()=>document.querySelectorAll('[role="option"]').length===0);await page.getByRole('searchbox').fill(query);
  await page.waitForFunction(suffix=>[...document.querySelectorAll('[role="option"] a')].some(a=>a.getAttribute('href')?.includes(suffix)),suffix);
  queries.push({query,options:await page.getByRole('option').getByRole('link').evaluateAll(xs=>xs.map(a=>({text:a.textContent,href:a.getAttribute('href')})))});
 }
 await page.getByRole('option').getByRole('link').filter({hasText:'修订单实验'}).first().click();await page.waitForURL(/labs\/revision-ledger/);
 for(const [from,to] of [['models/mistral-small-models','models/mistral-general-models'],['course/09-modern-architectures/mixture-of-experts','papers/mistral-general'],['course/13-inference-deployment/kv-cache','labs/revision-ledger'],['models/mistral-general-models','papers/mistral-general'],['papers/mistral-general','labs/revision-ledger'],['labs/revision-ledger','papers/mistral-general']]){
  await page.goto(base+from);await page.locator('.reading-toolbar').waitFor();await page.waitForLoadState('networkidle');const href='/llm-from-zero/zh-cn/'+to;await page.locator('a[href="'+href+'"]').filter({visible:true}).first().click();await page.waitForURL(base+to);await page.waitForLoadState('networkidle');links.push({from,to});
 }
 await page.goto(base+'labs/revision-ledger');await page.waitForLoadState('networkidle');await page.locator('.vp-doc a[href$="#mistral-resource"]').click();await page.waitForURL(/#mistral-resource$/);await page.locator('#mistral-resource').waitFor({state:'attached'});await page.waitForTimeout(700);
 let target=await page.evaluate(()=>{const e=document.getElementById(location.hash.slice(1));return {top:e.getBoundingClientRect().top,scrollY}});assert(target.top>=0&&target.top<280,JSON.stringify(target));anchors.push({id:'mistral-resource',via:'content_link',...target});
 await page.goto(base+'labs/revision-ledger#revision-ledger');await page.locator('[data-revision-ledger]').waitFor();await page.waitForTimeout(1100);
 target=await page.evaluate(()=>{const e=document.getElementById(location.hash.slice(1));return {top:e.getBoundingClientRect().top,scrollY}});assert(target.top>=0&&target.top<280,JSON.stringify(target));anchors.push({id:'revision-ledger',via:'direct_fragment_navigation',...target});
 await page.setViewportSize({width:390,height:844});await page.evaluate(()=>window.scrollTo({top:0,behavior:'instant'}));
 await page.getByRole('button',{name:'mobile navigation',exact:true}).click();await page.locator('#VPNavScreen').getByRole('link',{name:'我的阅读',exact:true}).click();await page.waitForURL(base+'reading');
 const library=await page.locator('.reading-library').innerText();for(const title of ['Mistral通用路线','Mistral通用原文','修订单实验'])assert(library.includes(title),'favorite '+title);
 await page.goto(base+'papers/mistral-general');await page.getByRole('button',{name:'目录',exact:true}).click();await page.locator('#VPSidebarNav').waitFor();assert((await page.locator('#VPSidebarNav').innerText()).includes('Mistral通用原文'),'sidebar');
 await page.screenshot({path:'output/playwright/mistral-general-formal-v1/production-v2/sidebar-390.png',animations:'disabled'});await page.keyboard.press('Escape');
 return {passed:true,search_queries:queries,crosslinks:links,anchors,favorites:3,code_copies:1,downloads:1,mobile_navigation:true,sidebar_entry:true,audit:page.__mistralGeneralAudit};
}
