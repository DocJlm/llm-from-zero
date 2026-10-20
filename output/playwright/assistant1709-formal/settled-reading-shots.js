async page => {
 await page.setViewportSize({width:1280,height:960});
 const top=page.getByRole('button',{name:/按回车回到顶部/});
 if(await top.count())await top.press('Enter');
 await page.waitForFunction(()=>scrollY===0,{},{timeout:3000});
 const shots=['v3-course-top-settled.png','v3-formula.png','v3-mobile-reading-settled.png'];
 await page.screenshot({path:'output/playwright/assistant1709-formal/'+shots[0],animations:'disabled'});
 const math=page.locator('.vp-doc .katex-display');if(await math.count()!==1)throw Error('formula count');
 await math.screenshot({path:'output/playwright/assistant1709-formal/'+shots[1],animations:'disabled'});
 await page.getByRole('button',{name:'阅读设置',exact:true}).click();
 await page.setViewportSize({width:390,height:844});
 await page.waitForFunction(()=>{const s=document.querySelector('.VPSidebar');return !s||getComputedStyle(s).display==='none'||s.getBoundingClientRect().right<=1},{},{timeout:5000});
 const font=page.getByRole('slider',{name:/^字号 /});await font.focus();await font.press('End');
 await page.screenshot({path:'output/playwright/assistant1709-formal/'+shots[2],animations:'disabled'});
 const measured=await page.evaluate(()=>({font:getComputedStyle(document.querySelector('.vp-doc')).fontSize,viewport:innerWidth,width:document.documentElement.scrollWidth,sidebarRight:document.querySelector('.VPSidebar')?.getBoundingClientRect().right}));
 if(measured.font!=='22px'||measured.width>measured.viewport+1||measured.sidebarRight>1)throw Error('settled layout');
 await page.getByRole('button',{name:'恢复默认',exact:true}).click();await page.keyboard.press('Escape');await page.setViewportSize({width:1280,height:960});
 return {passed:true,measured,shots,diagnostics:page.assistantQA};
}
