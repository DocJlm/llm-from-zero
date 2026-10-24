async page => {
 const origin='http://127.0.0.1:4211',base=origin+'/llm-from-zero/zh-cn/';const assert=(v,m)=>{if(!v)throw Error(m)};const results=[],screenshots=[];
 await page.context().grantPermissions(['clipboard-read','clipboard-write'],{origin});
 await page.goto(base+'labs/preserve-edits');await page.locator('[data-image-mask]').waitFor();
 for(let i=0;i<3;i++){const block=page.locator('div[class*="language-"]').nth(i),expected=await block.locator('pre code').innerText();await block.hover();await block.getByTitle('复制代码',{exact:true}).click();const actual=await page.evaluate(()=>navigator.clipboard.readText());const normalized=actual.replace(/\r\n/g,'\n');assert(normalized===expected||normalized===expected+'\n','code copy '+i);results.push({copy:i,characters:actual.length,CRLF:(actual.match(/\r\n/g)||[]).length,only_OS_newlines_normalized:true})}
 const downloadPromise=page.waitForEvent('download');await page.getByRole('link',{name:'下载完整CPU包',exact:true}).click();const download=await downloadPromise;await download.saveAs('output/playwright/hunyuan-image-formal/downloaded-lab151.zip');assert(await download.failure()===null,'download');results.push({download:download.suggestedFilename()});
 const paths=['models/hunyuan-image','papers/hunyuan-dit','papers/hunyuan-image30','labs/preserve-edits'];
 for(let i=0;i<4;i++){
  await page.goto(base+paths[i]);await page.locator('.reading-toolbar').waitFor();
  const target=paths[(i+1)%4];await page.locator('.vp-doc a[href="/llm-from-zero/zh-cn/'+target+'"]').first().click();await page.waitForURL(base+target);results.push({from:paths[i],to:target});
 }
 await page.setViewportSize({width:390,height:844});await page.evaluate(()=>window.scrollTo(0,0));await page.getByRole('button',{name:'mobile navigation',exact:true}).click();await page.locator('#VPNavScreen').waitFor();await page.locator('#VPNavScreen').getByRole('link',{name:'我的阅读',exact:true}).click();await page.waitForURL(base+'reading');
 const library=await page.locator('.reading-library').innerText();for(const title of ['混元图像生成','读HunyuanDiT','读HunyuanImage','改一格'])assert(library.includes(title),'favorite library '+title);results.push({favorite_library_contains_four:true});
 await page.goto(base+'labs/preserve-edits');await page.getByRole('button',{name:'目录',exact:true}).click();await page.locator('#VPSidebarNav').waitFor();const current=page.locator('#VPSidebarNav a[href="/llm-from-zero/zh-cn/labs/preserve-edits"]');
 if(await current.isVisible()){await current.click();await page.waitForFunction(()=>!document.querySelector('.VPSidebar.open'));results.push({mobile_current_sidebar_link:true})}else {await page.keyboard.press('Escape');results.push({mobile_sidebar_opened:true,current_link_collapsed:true})}
 await page.setViewportSize({width:768,height:900});await page.evaluate(()=>window.scrollTo(0,0));await page.waitForTimeout(300);const nav=await page.locator('.VPNavBarMenu a').evaluateAll(xs=>xs.map(e=>({text:e.textContent,right:e.getBoundingClientRect().right,left:e.getBoundingClientRect().left})));assert(nav.length===6&&nav.every(x=>x.right<=768&&x.left>=0),'six tablet nav links');await page.screenshot({path:'output/playwright/hunyuan-image-formal/nav-final-768.png'});screenshots.push('output/playwright/hunyuan-image-formal/nav-final-768.png');
 await page.setViewportSize({width:1365,height:1000});
 for(const slug of paths){await page.goto(base+slug);await page.locator('.reading-toolbar').waitFor();await page.getByRole('button',{name:'阅读设置',exact:true}).click();await page.getByRole('button',{name:'恢复默认',exact:true}).click();await page.keyboard.press('Escape');await page.evaluate(()=>document.documentElement.classList.remove('dark'));
  for(const summary of await page.locator('.check-question summary').all())await summary.click();if(slug.startsWith('labs'))await page.locator('#full-design summary').click();
  await page.evaluate(()=>window.scrollTo(0,0));const file='output/playwright/hunyuan-image-formal/full-'+slug.replace('/','-')+'.png';await page.screenshot({path:file,fullPage:true,animations:'disabled'});screenshots.push(file);
 }
 return {passed:true,code_copies:3,crosslinks:4,favorite_library:4,tablet_nav_links:nav,mobile_navigation:true,download:true,results,screenshots,errors:page.__imageAudit||null};
}
