async page => {
 const assert=(v,m)=>{if(!v)throw Error(m)},origin='http://127.0.0.1:4223',base=origin+'/llm-from-zero/zh-cn/',queries=[],links=[];
 await page.setViewportSize({width:1365,height:900});await page.context().grantPermissions(['clipboard-read','clipboard-write'],{origin});await page.goto(base+'papers/cola');await page.locator('[data-cola-probability]').waitFor();
 const block=page.locator('div[class*="language-"]').first(),expected=await block.locator('pre code').innerText();await block.hover();await block.getByTitle('复制代码',{exact:true}).click();await page.waitForTimeout(250);const copied=(await page.evaluate(()=>navigator.clipboard.readText())).replace(/\r\n/g,'\n');assert(copied===expected||copied===expected+'\n','code copy');
 const wait=page.waitForEvent('download');await page.getByRole('link',{name:'Cola连续latent伴随包',exact:true}).click();const download=await wait;await download.saveAs('output/playwright/cola-formal-v1/downloaded-source.zip');assert(await download.failure()===null,'download');
 await page.getByRole('button',{name:'搜索教程',exact:true}).click();
 for(const [query,suffix] of [['Cola','papers/cola'],['连续latent路线','models/seed-continuous'],['两个下界','papers/cola#']]){
  await page.getByRole('searchbox').fill('');await page.waitForFunction(()=>document.querySelectorAll('[role="option"]').length===0);await page.getByRole('searchbox').fill(query);
  await page.waitForFunction(suffix=>[...document.querySelectorAll('[role="option"] a')].some(a=>a.getAttribute('href')?.includes(suffix)),suffix);
  queries.push({query,options:await page.getByRole('option').getByRole('link').evaluateAll(xs=>xs.map(a=>({text:a.textContent,href:a.getAttribute('href')})))})
 }
 await page.getByRole('option').getByRole('link').filter({hasText:'Cola'}).first().click();await page.waitForURL(/papers\/cola/);
 for(const [from,to] of [['papers/cola','models/seed-continuous'],['models/seed-continuous','papers/cola']]){
  await page.goto(base+from);await page.locator('.reading-toolbar').waitFor();await page.locator('.vp-doc a[href="/llm-from-zero/zh-cn/'+to+'"]').first().click();await page.waitForURL(base+to);links.push({from,to})
 }
 await page.goto(base+'models/seed-continuous');await page.getByRole('link',{name:'Cola带读的交互与配套实验',exact:true}).click();await page.waitForURL(/papers\/cola#/);
 const anchor=await page.evaluate(()=>({id:decodeURIComponent(location.hash.slice(1)),exists:!!document.getElementById(decodeURIComponent(location.hash.slice(1)))}));assert(anchor.exists,'model anchor target');
 await page.setViewportSize({width:390,height:844});await page.evaluate(()=>window.scrollTo({top:0,behavior:'instant'}));await page.getByRole('button',{name:'mobile navigation',exact:true}).click();await page.locator('#VPNavScreen').getByRole('link',{name:'我的阅读',exact:true}).click();await page.waitForURL(base+'reading');const library=await page.locator('.reading-library').innerText();assert(library.includes('连续latent路线')&&library.includes('先生成潜变量'),'favorites');
 await page.goto(base+'papers/cola');await page.getByRole('button',{name:'目录',exact:true}).click();await page.locator('#VPSidebarNav').waitFor();await page.waitForTimeout(350);assert((await page.locator('#VPSidebarNav').innerText()).includes('Cola'),'sidebar entry');await page.screenshot({path:'output/playwright/cola-formal-v1/sidebar-390.png',animations:'disabled'});await page.keyboard.press('Escape');
 return {passed:true,code_copies:1,downloads:1,search_queries:queries,crosslinks:links,anchor,favorites:2,mobile_navigation:true,sidebar_entry:true,audit:page.__colaAudit};
}
