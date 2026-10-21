async page => {
 const panel=page.locator('[data-context-mode="budget"]');await page.setViewportSize({width:320,height:780});await page.emulateMedia({colorScheme:'dark'});await page.waitForFunction(()=>document.documentElement.classList.contains('dark'))
 await panel.getByRole('combobox',{name:'载入预算案例',exact:true}).selectOption('1m-config-fit-tokenizer-over')
 const region=panel.getByRole('region',{name:'长度声明与余量对照，可横向滚动'});await region.evaluate(el=>scrollTo(0,el.getBoundingClientRect().top+scrollY-100));await region.focus();for(let i=0;i<10;i++)await region.press('ArrowRight')
 const metrics=await region.evaluate(el=>({left:el.scrollLeft,client:el.clientWidth,width:el.scrollWidth}));if(metrics.width>metrics.client&&metrics.left===0)throw new Error('long numbers did not scroll')
 if(await page.evaluate(()=>document.documentElement.scrollWidth>document.documentElement.clientWidth+1))throw new Error('page overflow')
 await page.waitForFunction(()=>document.getAnimations().every(a=>a.playState!=='running'));const screenshot='output/playwright/chatglm-formal-final/budget-1m-320-dark-right.png';await page.screenshot({path:screenshot})
 await page.setViewportSize({width:1365,height:1000});await page.emulateMedia({colorScheme:'light'});await panel.getByRole('button',{name:'复位本例'}).click()
 return {passed:true,metrics,screenshots:[screenshot]}
}
