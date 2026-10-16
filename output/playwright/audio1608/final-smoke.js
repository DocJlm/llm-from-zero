async page => {
 const errors=[],warnings=[],badResponses=[],shots=[];
 page.on('pageerror',e=>errors.push(String(e)));page.on('console',m=>{if(['warning','error'].includes(m.type()))warnings.push(m.text());});page.on('response',r=>{if(r.status()>=400)badResponses.push({url:r.url(),status:r.status()});});
 const capture=async(mode,name,offset=140)=>{const e=page.locator('.audio-input-lab[data-mode="'+mode+'"]');await e.evaluate(e=>e.scrollIntoView({block:'start',behavior:'instant'}));await page.evaluate(y=>window.scrollBy(0,-y),offset);await page.waitForTimeout(180);const path='output/playwright/audio1608/'+name+'.png';await page.screenshot({path,fullPage:false});shots.push(path);};
 const text=await page.locator('[data-value="window-bounds"]').textContent();if(!text.includes('蓝色')||text.includes('绿色'))throw Error('color wording');
 if(await page.locator('.audio-input-lab').count()!==8)throw Error('widgets');
 await page.setViewportSize({width:1440,height:1000});
 await page.getByRole('button',{name:'搜索教程',exact:true}).click();await page.getByRole('searchbox').fill('48001');
 const results=page.locator('.VPLocalSearchBox a[href*="audio-inputs"]');await results.first().waitFor({state:'visible'});
 const fulltext=await results.evaluateAll(es=>es.map(e=>({text:e.textContent,href:e.getAttribute('href')})));if(!fulltext.length)throw Error('fulltext');
 await page.screenshot({path:'output/playwright/audio1608/fulltext-search.png',fullPage:false});shots.push('output/playwright/audio1608/fulltext-search.png');await results.first().click();
 const searchUrl=page.url();await page.locator('.audio-input-lab').first().waitFor();
 await capture('codec','final-desktop-codec-top');await page.evaluate(()=>window.scrollBy(0,680));await page.waitForTimeout(180);await page.screenshot({path:'output/playwright/audio1608/final-desktop-codec-bottom.png',fullPage:false});shots.push('output/playwright/audio1608/final-desktop-codec-bottom.png');
 await page.getByRole('switch',{name:'切换为深色',exact:true}).click();await capture('codec','final-desktop-codec-dark');await page.getByRole('switch',{name:'切换为浅色',exact:true}).click();
 await page.setViewportSize({width:390,height:844});await capture('windows','final-mobile-windows-top');await page.evaluate(()=>window.scrollBy(0,610));await page.waitForTimeout(180);await page.screenshot({path:'output/playwright/audio1608/final-mobile-windows-bottom.png',fullPage:false});shots.push('output/playwright/audio1608/final-mobile-windows-bottom.png');
 const final=await page.evaluate(()=>({width:innerWidth,rootWidth:document.documentElement.scrollWidth,widgets:document.querySelectorAll('.audio-input-lab').length,math:document.querySelectorAll('.vp-doc .katex').length,windowText:document.querySelector('[data-value="window-bounds"]').textContent}));
 if(final.rootWidth>final.width||final.math!==265||errors.length||warnings.length||badResponses.length)throw Error(JSON.stringify({final,errors,warnings,badResponses}));
 return {passed:true,final,fulltext,searchUrl,errors,warnings,badResponses,screenshots:shots,scope:'After final build exit0; earlier 404 occurred during rebuild and is excluded from this final observation window.'};
}
