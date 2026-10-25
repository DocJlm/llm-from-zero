async page => {
 const origin='http://127.0.0.1:4217',base=origin+'/llm-from-zero/zh-cn/',assert=(ok,m)=>{if(!ok)throw Error(m)},results=[],screenshots=[];
 await page.context().grantPermissions(['clipboard-read','clipboard-write'],{origin});await page.goto(base+'labs/warehouse-route');await page.locator('[data-warehouse-route]').waitFor();
 const block=page.locator('div[class*="language-"]').first(),expected=await block.locator('pre code').innerText();await block.hover();await block.getByTitle('复制代码',{exact:true}).click();
 const copied=await page.evaluate(()=>navigator.clipboard.readText()),normalized=copied.replace(/\r\n/g,'\n');assert(normalized===expected||normalized===expected+'\n','copy command block');results.push({copy:0,characters:copied.length});
 for(const [label,file] of [['源码、配置与数据包','downloaded-source.zip'],['独立评分包','downloaded-scorer.zip'],['三个诊断actor推理包','downloaded-neural.zip'],['真实版本队列包','downloaded-queue.zip']]){
  const pending=page.waitForEvent('download');await page.getByRole('link',{name:label,exact:true}).click();const download=await pending;await download.saveAs('output/playwright/seed-formal/'+file);assert(await download.failure()===null,'download');results.push({download:download.suggestedFilename(),saved:file});
 }
 const paths=['models/seed-thinking','papers/seed-thinking','labs/warehouse-route'];
 for(let i=0;i<3;i++){await page.goto(base+paths[i]);await page.locator('.reading-toolbar').waitFor();const target=paths[(i+1)%3];await page.locator('.vp-doc a[href="/llm-from-zero/zh-cn/'+target+'"]').first().click();await page.waitForURL(base+target);results.push({from:paths[i],to:target})}
 await page.setViewportSize({width:390,height:844});await page.evaluate(()=>window.scrollTo(0,0));await page.getByRole('button',{name:'mobile navigation',exact:true}).click();await page.locator('#VPNavScreen').waitFor();await page.locator('#VPNavScreen').getByRole('link',{name:'我的阅读',exact:true}).click();await page.waitForURL(base+'reading');
 const library=await page.locator('.reading-library').innerText();for(const title of ['长推理先要有可信的反馈','把奖励、优势和采样成本逐项对上','仓库路线实验'])assert(library.includes(title),'favorite '+title);results.push({favorites_restored:3});
 await page.goto(base+'labs/warehouse-route');await page.getByRole('button',{name:'目录',exact:true}).click();await page.locator('#VPSidebarNav').waitFor();assert((await page.locator('#VPSidebarNav').innerText()).includes('Seed与推理训练'),'sidebar group');await page.keyboard.press('Escape');
 await page.setViewportSize({width:768,height:900});await page.evaluate(()=>window.scrollTo(0,0));const nav=await page.locator('.VPNavBarMenu a').evaluateAll(xs=>xs.map(e=>({text:e.textContent,right:e.getBoundingClientRect().right,left:e.getBoundingClientRect().left})));assert(nav.length===6&&nav.every(x=>x.right<=768&&x.left>=0),'tablet nav');
 await page.goto(base+'labs/warehouse-route');await page.locator('[data-seed-queue]').waitFor();await page.getByRole('button',{name:'阅读设置',exact:true}).click();await page.getByRole('button',{name:'恢复默认',exact:true}).click();await page.keyboard.press('Escape');
 for(const width of [390,1365])for(const dark of [false,true]){
  await page.setViewportSize({width,height:1000});await page.evaluate(v=>document.documentElement.classList.toggle('dark',v),dark);
  for(const [kind,selector] of [['route','[data-warehouse-route]'],['advantage','[data-seed-advantage]'],['queue','[data-seed-queue]']]){
   const widget=page.locator(selector);await widget.scrollIntoViewIfNeeded();const file=`output/playwright/seed-formal/widget-${kind}-${width}-${dark?'dark':'light'}.png`;await widget.screenshot({path:file,animations:'disabled'});screenshots.push(file);
  }
 }
 return {passed:true,code_copies:1,crosslinks:3,favorites:3,mobile_navigation:true,tablet_nav:nav,downloads:4,results,screenshots,audit:page.__seedAudit};
}
