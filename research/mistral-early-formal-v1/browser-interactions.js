async page => {
 const assert=(v,m)=>{if(!v)throw Error(m)},base='http://127.0.0.1:4231/llm-from-zero/zh-cn/',checks=[];
 await page.setViewportSize({width:1365,height:900});await page.goto(base+'papers/mistral-7b');await page.locator('[data-mistral-window]').waitFor();
 const input=async(selector,n)=>{const el=page.locator(selector);await el.focus();await el.press('Home');for(let i=0;i<n;i++)await el.press('ArrowRight')};
 assert((await page.locator('[data-window-status]').innerText()).includes('依据9：经层传递'),'default window');
 await page.locator('[data-position="8"]').click();assert((await page.locator('[data-window-status]').innerText()).includes('超过范围'),'evidence8');
 await input('[data-window-l]',2);assert((await page.locator('[data-window-status]').innerText()).includes('经层传递'),'layer3 reaches8');
 await input('[data-window-w]',0);assert((await page.locator('[data-window-status]').innerText()).includes('超过范围'),'window1');
 await page.locator('[data-window-reset]').click();await input('[data-window-q]',6);await input('[data-window-w]',2);
 const slots=await page.locator('[data-cache-position]').allTextContents();assert(JSON.stringify(slots)===JSON.stringify(['6','4','5']),'absolute slot identity '+slots);checks.push({name:'cache q6 W3',slots});
 await page.locator('[data-window-wrong]').check();assert((await page.locator('[data-window-error]').innerText()).includes('3、4、5、6（4格）'),'historical W+1');
 await input('[data-window-q]',1);assert((await page.locator('[data-window-error]').innerText()).includes('0、1（2格）'),'clipped start');
 await page.locator('[data-position="15"]').click();assert((await page.locator('[data-window-status]').innerText()).includes('未来位置'),'causality');
 await page.locator('[data-window-reset]').click();checks.push({name:'window states and keyboard controls',passed:true});
 await page.goto(base+'papers/mixtral');await page.locator('[data-mistral-router]').waitFor();
 assert((await page.locator('[data-router-selected]').innerText()).includes('专家0和5'),'default route');assert((await page.locator('[data-router-output]').innerText())==='(1.5379，0.2689)','default output');
 await page.locator('[data-router-wrong]').check();assert((await page.locator('[data-router-error]').innerText()).includes('0.865'),'wrong normalization');
 await input('[data-expert-logit="1"]',16);assert((await page.locator('[data-router-selected]').innerText()).includes('专家1和0'),'expert changes');
 await page.locator('[data-router-tie]').click();assert((await page.locator('[data-router-selected]').innerText()).includes('专家0和1'),'tie selection');assert(await page.locator('[data-expert-weight="0"]').innerText()==='0.5','tie weight');
 await page.locator('[data-router-reset]').click();await page.locator('[data-router-repeat] summary').click();
 for(const [scenario,wanted] of [['sameFirst',['是','是','否']],['sharedSecond',['否','是','否']],['reversed',['否','是','是']],['disjoint',['否','否','否']]]){
  await page.locator('[data-router-scenario]').selectOption(scenario);const flags=await page.locator('[data-router-repeat] tbody tr td:first-of-type').allTextContents();assert(JSON.stringify(flags)===JSON.stringify(wanted),scenario+JSON.stringify(flags));checks.push({scenario,flags});
 }
 await page.locator('[data-router-reset]').click();
 await page.setViewportSize({width:320,height:900});const scroll=page.locator('[data-mistral-router] .mi-scroll').first();await scroll.scrollIntoViewIfNeeded();await scroll.focus();for(let i=0;i<12;i++)await page.keyboard.press('ArrowRight');await page.waitForTimeout(180);
 const keyboard=await scroll.evaluate(e=>({left:e.scrollLeft,max:e.scrollWidth-e.clientWidth}));assert(keyboard.max>0&&keyboard.left>0,'keyboard table scroll');
 await scroll.evaluate(e=>e.scrollLeft=0);await scroll.hover();await page.mouse.wheel(300,0);await page.waitForTimeout(150);const mouse=await scroll.evaluate(e=>e.scrollLeft);assert(mouse>0,'mouse table scroll');
 await page.screenshot({path:'output/playwright/mistral-early-formal-v1/router-keyboard-320.png',animations:'disabled'});
 return {passed:true,checks,keyboard,mouse,audit:page.__mistralAudit};
}
