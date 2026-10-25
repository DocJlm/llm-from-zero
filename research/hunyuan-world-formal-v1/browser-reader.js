async page => {
 const origin='http://127.0.0.1:4215',base=origin+'/llm-from-zero/zh-cn/',assert=(ok,m)=>{if(!ok)throw Error(m)},results=[],screenshots=[];
 await page.context().grantPermissions(['clipboard-read','clipboard-write'],{origin});await page.goto(base+'labs/doorway-world');await page.locator('[data-control="world-variant"]').waitFor();
 for(let i=0;i<3;i++){const block=page.locator('div[class*="language-"]').nth(i),expected=await block.locator('pre code').innerText();await block.hover();await block.getByTitle('复制代码',{exact:true}).click();const actual=await page.evaluate(()=>navigator.clipboard.readText());const normalized=actual.replace(/\r\n/g,'\n');assert(normalized===expected||normalized===expected+'\n','copy '+i);results.push({copy:i,characters:actual.length})}
 for(const [label,file] of [['下载评估练习包','downloaded-evaluation.zip'],['原80成员推理资产包','downloaded-assets.zip']]){
  const pending=page.waitForEvent('download');await page.getByRole('link',{name:label,exact:true}).click();const download=await pending;await download.saveAs('output/playwright/hunyuan-world-formal/'+file);assert(await download.failure()===null,'download');results.push({download:download.suggestedFilename(),saved:file});
 }
 const paths=['models/hunyuan-world','papers/hunyuan-world1','papers/worldmirror','papers/worldplay','papers/hunyuan-world2','labs/doorway-world'];
 for(let i=0;i<6;i++){await page.goto(base+paths[i]);await page.locator('.reading-toolbar').waitFor();const target=paths[(i+1)%6];await page.locator('.vp-doc a[href="/llm-from-zero/zh-cn/'+target+'"]').first().click();await page.waitForURL(base+target);results.push({from:paths[i],to:target})}
 await page.setViewportSize({width:390,height:844});await page.evaluate(()=>window.scrollTo(0,0));await page.getByRole('button',{name:'mobile navigation',exact:true}).click();await page.locator('#VPNavScreen').waitFor();await page.locator('#VPNavScreen').getByRole('link',{name:'我的阅读',exact:true}).click();await page.waitForURL(base+'reading');
 const library=await page.locator('.reading-library').innerText();for(const title of ['混元世界','HunyuanWorld 1.0','WorldMirror','WorldPlay','HY-World 2.0','门后还有什么'])assert(library.includes(title),'favorite '+title);results.push({favorites_restored:6});
 await page.goto(base+'labs/doorway-world');await page.getByRole('button',{name:'目录',exact:true}).click();await page.locator('#VPSidebarNav').waitFor();assert((await page.locator('#VPSidebarNav').innerText()).includes('世界生成与重建'),'sidebar group');await page.keyboard.press('Escape');
 await page.setViewportSize({width:768,height:900});await page.evaluate(()=>window.scrollTo(0,0));const nav=await page.locator('.VPNavBarMenu a').evaluateAll(xs=>xs.map(e=>({text:e.textContent,right:e.getBoundingClientRect().right,left:e.getBoundingClientRect().left})));assert(nav.length===6&&nav.every(x=>x.right<=768&&x.left>=0),'tablet nav');
 await page.setViewportSize({width:1365,height:1000});
 for(const slug of paths){await page.goto(base+slug);await page.locator('.reading-toolbar').waitFor();await page.locator('[data-hidden-branch],[data-persistent-world]').first().waitFor();await page.waitForFunction(()=>[...document.querySelectorAll('.branch-lab img')].every(im=>im.complete&&im.naturalWidth===96));
  await page.getByRole('button',{name:'阅读设置',exact:true}).click();await page.getByRole('button',{name:'恢复默认',exact:true}).click();await page.keyboard.press('Escape');await page.evaluate(()=>document.documentElement.classList.remove('dark'));
  for(const summary of await page.locator('.check-question summary').all())await summary.click();await page.evaluate(()=>window.scrollTo(0,0));const file='output/playwright/hunyuan-world-formal/full-'+slug.replace('/','-')+'.png';await page.screenshot({path:file,fullPage:true,animations:'disabled'});screenshots.push(file);
 }
 return {passed:true,code_copies:3,crosslinks:6,favorites:6,mobile_navigation:true,tablet_nav:nav,downloads:2,results,screenshots,errors:page.__worldAudit||null};
}
