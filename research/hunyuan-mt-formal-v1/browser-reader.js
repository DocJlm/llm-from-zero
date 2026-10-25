async page => {
 const origin='http://127.0.0.1:4216',base=origin+'/llm-from-zero/zh-cn/',assert=(ok,m)=>{if(!ok)throw Error(m)},results=[],screenshots=[];
 await page.context().grantPermissions(['clipboard-read','clipboard-write'],{origin});await page.goto(base+'labs/reservation-translation');await page.locator('[data-translation-contract]').waitFor();
 for(let i=0;i<2;i++){const block=page.locator('div[class*="language-"]').nth(i),expected=await block.locator('pre code').innerText();await block.hover();await block.getByTitle('复制代码',{exact:true}).click();const actual=await page.evaluate(()=>navigator.clipboard.readText());const normalized=actual.replace(/\r\n/g,'\n');assert(normalized===expected||normalized===expected+'\n','copy '+i);results.push({copy:i,characters:actual.length})}
 for(const [label,file] of [['代码、数据与诊断结果包','downloaded-source.zip'],['独立PTQ推理包','downloaded-ptq.zip'],['规则评分小包','downloaded-scorer.zip']]){
  const pending=page.waitForEvent('download');await page.getByRole('link',{name:label,exact:true}).click();const download=await pending;await download.saveAs('output/playwright/hunyuan-mt-formal/'+file);assert(await download.failure()===null,'download');results.push({download:download.suggestedFilename(),saved:file});
 }
 const paths=['models/hunyuan-mt','papers/hunyuan-mt1','papers/hy-mt15','papers/hy-mt2','labs/reservation-translation'];
 for(let i=0;i<5;i++){await page.goto(base+paths[i]);await page.locator('.reading-toolbar').waitFor();const target=paths[(i+1)%5];await page.locator('.vp-doc a[href="/llm-from-zero/zh-cn/'+target+'"]').first().click();await page.waitForURL(base+target);results.push({from:paths[i],to:target})}
 await page.setViewportSize({width:390,height:844});await page.evaluate(()=>window.scrollTo(0,0));await page.getByRole('button',{name:'mobile navigation',exact:true}).click();await page.locator('#VPNavScreen').waitFor();await page.locator('#VPNavScreen').getByRole('link',{name:'我的阅读',exact:true}).click();await page.waitForURL(base+'reading');
 const library=await page.locator('.reading-library').innerText();for(const title of ['混元翻译模型','Hunyuan-MT带读','HY-MT1.5带读','Hy-MT2带读','预约通知翻译'])assert(library.includes(title),'favorite '+title);results.push({favorites_restored:5});
 await page.goto(base+'labs/reservation-translation');await page.getByRole('button',{name:'目录',exact:true}).click();await page.locator('#VPSidebarNav').waitFor();assert((await page.locator('#VPSidebarNav').innerText()).includes('翻译与专用模型'),'sidebar group');await page.keyboard.press('Escape');
 await page.setViewportSize({width:768,height:900});await page.evaluate(()=>window.scrollTo(0,0));const nav=await page.locator('.VPNavBarMenu a').evaluateAll(xs=>xs.map(e=>({text:e.textContent,right:e.getBoundingClientRect().right,left:e.getBoundingClientRect().left})));assert(nav.length===6&&nav.every(x=>x.right<=768&&x.left>=0),'tablet nav');
 await page.goto(base+'labs/reservation-translation');await page.locator('[data-translation-packed]').waitFor();
 await page.getByRole('button',{name:'阅读设置',exact:true}).click();await page.getByRole('button',{name:'恢复默认',exact:true}).click();await page.keyboard.press('Escape');
 for(const width of [390,1365])for(const dark of [false,true]){
  await page.setViewportSize({width,height:1000});await page.evaluate(value=>document.documentElement.classList.toggle('dark',value),dark);
  for(const kind of ['contract','kl','packed']){const widget=page.locator('[data-translation-'+kind+']');await widget.scrollIntoViewIfNeeded();const file=`output/playwright/hunyuan-mt-formal/widget-${kind}-${width}-${dark?'dark':'light'}.png`;await widget.screenshot({path:file,animations:'disabled'});screenshots.push(file)}
 }
 return {passed:true,code_copies:2,crosslinks:5,favorites:5,mobile_navigation:true,tablet_nav:nav,downloads:3,results,screenshots,audit:page.__mtAudit};
}
