async page => {
 const assert=(v,m)=>{if(!v)throw Error(m)},base='http://127.0.0.1:4232/llm-from-zero/zh-cn/',checks=[];
 await page.setViewportSize({width:1365,height:900});await page.goto(base+'papers/ministral3');await page.locator('[data-ministral-layer]').waitFor();
 const input=async(selector,n)=>{const el=page.locator(selector);await el.focus();await el.press('Home');for(let i=0;i<n+3;i++)await el.press('ArrowRight')};
 const status=()=>page.locator('[data-layer-status]').innerText();
 assert((await status()).includes('入选排名 B、A；执行 A → B'),'default order');
 assert((await page.locator('[data-layer-correct]').innerText()).includes('B (5, 7)'),'default correct');
 await page.locator('[data-layer-compare]').check();assert((await page.locator('[data-layer-wrong]').innerText()).includes('A (7, 3)'),'wrong order');
 await input('[data-layer-x]',0);await input('[data-layer-y]',0);assert((await page.locator('[data-layer-wrong]').innerText()).includes('这个输入恰好'),'coincident output');
 await page.locator('[data-layer-keep]').selectOption('1');assert((await page.locator('[data-layer-wrong]').innerText()).includes('层顺序相同'),'identical order distinguishes coincidence');
 await page.locator('[data-layer-reset]').click();await page.locator('[data-layer-inverse]').check();assert((await status()).includes('入选排名 C、A；执行 A → C'),'inverse score');
 assert((await page.locator('[data-layer-correct]').innerText()).includes('C (10, 2)'),'inverse output');
 await page.locator('[data-layer-keep]').selectOption('3');await page.locator('[data-layer-compare]').check();assert((await page.locator('[data-layer-wrong]').innerText()).includes('B (6, 8)'),'three-layer wrong path');
 await page.locator('[data-layer-reset]').click();assert(!await page.locator('[data-layer-inverse]').isChecked()&&!await page.locator('[data-layer-compare]').isChecked(),'reset layers');
 checks.push({name:'layer selection, ordering, coincidence and keyboard controls',passed:true});
 await page.goto(base+'models/mistral-small-models');await page.locator('[data-ministral-cascade]').waitFor();
 assert((await page.locator('[data-cascade-source]').innerText()).includes('4 层学生'),'cascade source');assert((await page.locator('[data-cascade-teacher]').innerText()).includes('6 层教师'),'fixed teacher');assert(await page.locator('[data-cascade-steps]').innerText()==='4000','include prior stage');
 await page.locator('[data-cascade-replace]').check();assert((await page.locator('[data-cascade-status]').innerText()).includes('教师也变了'),'wrong teacher');
 await page.locator('[data-cascade-path]').selectOption('direct');assert(await page.locator('[data-cascade-steps]').innerText()==='2000','direct budget');assert(await page.locator('[data-cascade-replace]').isDisabled()&&!await page.locator('[data-cascade-replace]').isChecked(),'inactive wrong teacher cleared');
 await page.locator('[data-cascade-path]').selectOption('cascade');assert(!await page.locator('[data-cascade-replace]').isChecked(),'wrong state not restored');await page.locator('[data-cascade-replace]').check();
 await page.locator('[data-cascade-target]').selectOption('medium');assert(await page.locator('[data-cascade-path]').isDisabled(),'medium no branch');assert(!await page.locator('[data-cascade-replace]').isChecked(),'medium clears wrong teacher');assert(await page.locator('[data-cascade-steps]').innerText()==='2000','medium budget');
 await page.locator('[data-cascade-reset]').click();checks.push({name:'cascade source/teacher, planned budget and inactive controls',passed:true});
 await page.setViewportSize({width:320,height:900});const scroll=page.locator('[data-ministral-cascade] .mn-scroll');await scroll.scrollIntoViewIfNeeded();await scroll.focus();for(let i=0;i<12;i++)await page.keyboard.press('ArrowRight');await page.waitForTimeout(180);
 const keyboard=await scroll.evaluate(e=>({left:e.scrollLeft,max:e.scrollWidth-e.clientWidth}));assert(keyboard.max>0&&keyboard.left>0,'keyboard scroll');await scroll.evaluate(e=>e.scrollLeft=0);await scroll.hover();await page.mouse.wheel(300,0);await page.waitForTimeout(150);const mouse=await scroll.evaluate(e=>e.scrollLeft);assert(mouse>0,'mouse scroll');
 await page.screenshot({path:'output/playwright/ministral3-formal-v1/final-v3/cascade-keyboard-320.png',animations:'disabled'});
 return {passed:true,checks,keyboard,mouse,audit:page.__ministral3Audit};
}
