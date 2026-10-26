async page => {
 const origin='http://127.0.0.1:4220',base=origin+'/llm-from-zero/zh-cn/',assert=(v,m)=>{if(!v)throw Error(m)},rows=[];
 await page.context().grantPermissions(['clipboard-read','clipboard-write'],{origin});await page.goto(base+'papers/seed-2x-evidence');await page.locator('[data-delivery-rubric]').waitFor();
 const block=page.locator('div[class*="language-"]').first(),expected=await block.locator('pre code').innerText();await block.hover();await block.getByTitle('复制代码',{exact:true}).click();const copied=(await page.evaluate(()=>navigator.clipboard.readText())).replace(/\r\n/g,'\n');assert(copied===expected||copied===expected+'\n','copy');
 const pending=page.waitForEvent('download');await page.getByRole('link',{name:'交付分数伴随包',exact:true}).click();const download=await pending;await download.saveAs('output/playwright/seed-2x-formal-v1/downloaded-source.zip');assert(await download.failure()===null,'download');
 const paths=['models/seed-2x-agents','papers/seed-2x-evidence'];
 for(let i=0;i<2;i++){await page.goto(base+paths[i]);await page.locator('.reading-toolbar').waitFor();const target=paths[1-i];await page.locator('.vp-doc a[href="/llm-from-zero/zh-cn/'+target+'"]').first().click();await page.waitForURL(base+target);rows.push({from:paths[i],to:target})}
 await page.setViewportSize({width:390,height:844});await page.evaluate(()=>window.scrollTo(0,0));await page.getByRole('button',{name:'mobile navigation',exact:true}).click();await page.locator('#VPNavScreen').waitFor();await page.locator('#VPNavScreen').getByRole('link',{name:'我的阅读',exact:true}).click();await page.waitForURL(base+'reading');
 const library=await page.locator('.reading-library').innerText();for(const title of ['交付一件事','把分数接回实际交付'])assert(library.includes(title),'favorite '+title);
 await page.goto(base+'papers/seed-2x-evidence');await page.getByRole('button',{name:'目录',exact:true}).click();await page.locator('#VPSidebarNav').waitFor();assert((await page.locator('#VPSidebarNav').innerText()).includes('Seed与推理训练'),'sidebar');await page.keyboard.press('Escape');
 await page.setViewportSize({width:768,height:900});await page.evaluate(()=>window.scrollTo(0,0));const nav=await page.locator('.VPNavBarMenu a').evaluateAll(xs=>xs.map(e=>({text:e.textContent,right:e.getBoundingClientRect().right,left:e.getBoundingClientRect().left})));assert(nav.length===6&&nav.every(x=>x.right<=768&&x.left>=0),'tablet nav');
 await page.getByRole('button',{name:'阅读设置',exact:true}).click();await page.getByRole('button',{name:'恢复默认',exact:true}).click();await page.keyboard.press('Escape');
 return {passed:true,code_copies:1,downloads:1,download_name:download.suggestedFilename(),crosslinks:2,favorites:2,mobile_navigation:true,tablet_nav:nav,rows,audit:page.__deliveryAudit};
}
