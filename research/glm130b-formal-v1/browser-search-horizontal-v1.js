async page => {
 const h=page.locator('.vp-doc h2').nth(3);await page.waitForFunction(()=>document.querySelectorAll('.vp-doc h2')[3].getBoundingClientRect().top>=0&&document.querySelectorAll('.vp-doc h2')[3].getBoundingClientRect().top<400)
 const search={url:page.url(),heading:await h.innerText(),top:await h.evaluate(el=>el.getBoundingClientRect().top)};if(!search.url.includes('#_4-'))throw new Error('search hash')
 await page.setViewportSize({width:320,height:780});await page.emulateMedia({colorScheme:'dark'});await page.waitForFunction(()=>document.documentElement.classList.contains('dark'))
 const region=page.getByRole('region',{name:'参数更新对照，可横向滚动',exact:true});await region.evaluate(el=>scrollTo(0,el.getBoundingClientRect().top+scrollY-100));await region.focus();for(let i=0;i<10;i++)await region.press('ArrowRight')
 await page.waitForFunction(()=>{const e=document.querySelector('[data-gradient-mode="updates"] .gs-scroll');return e.scrollLeft>0&&e.scrollLeft+e.clientWidth>=e.scrollWidth-1})
 await page.waitForFunction(()=>document.getAnimations().every(a=>a.playState!=='running'))
 const screenshot='output/playwright/glm130b-formal/updates-320-dark-table-right.png';await page.screenshot({path:screenshot});const horizontal=await region.evaluate(el=>({left:el.scrollLeft,width:el.scrollWidth,client:el.clientWidth}))
 await page.setViewportSize({width:1365,height:1000});await page.emulateMedia({colorScheme:'light'});await page.getByRole('link',{name:'我的阅读',exact:true}).click()
 return {passed:true,search,horizontal,screenshots:[screenshot]}
}
