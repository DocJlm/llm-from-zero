async page => {
 const checks=[];
 const font=page.getByRole('slider',{name:/^字号 /});await font.press('End');if(await font.inputValue()!=='22')throw Error('font');
 const layout=await page.evaluate(()=>({width:innerWidth,root:document.documentElement.scrollWidth,widgets:[...document.querySelectorAll('.speech-lab')].map(e=>({mode:e.dataset.asrMode,width:e.clientWidth,scroll:e.scrollWidth}))}));
 if(layout.root>layout.width||layout.widgets.some(w=>w.scroll>w.width+1))throw Error('font22 overflow');checks.push({font22:layout});
 await page.getByRole('button',{name:'恢复默认',exact:true}).click();await page.keyboard.press('Escape');
 await page.getByRole('button',{name:'收藏本篇',exact:true}).click();await page.evaluate(()=>window.scrollTo(0,20000));await page.waitForTimeout(450);
 const before=await page.evaluate(()=>({y:scrollY,bookmark:JSON.parse(localStorage.getItem('llm0-reading-bookmark:'+location.pathname)||'null')}));
 if(!before.bookmark||Math.abs(before.y-before.bookmark.scrollY)>2)throw Error('bookmark saved');
 await page.reload();await page.waitForTimeout(600);
 const after=await page.evaluate(()=>({y:scrollY,bookmark:JSON.parse(localStorage.getItem('llm0-reading-bookmark:'+location.pathname)||'null')}));
 if(Math.abs(before.y-after.y)>3||!await page.getByRole('button',{name:'已收藏',exact:true}).count())throw Error('persistence');checks.push({before,after});
 await page.getByRole('button',{name:'已收藏',exact:true}).click();await page.locator('.reading-progress').press('Enter');await page.waitForTimeout(1500);if(await page.evaluate(()=>scrollY)!==0)throw Error('back top');checks.push({progressKeyboardTop:0});
 await page.setViewportSize({width:1440,height:1000});
 await page.getByRole('link',{name:'上一节 声音怎样变成模型输入',exact:true}).click();await page.waitForURL('**/audio-inputs');
 return{passed:true,checks,previousUrl:page.url(),pager:await page.getByRole('navigation',{name:'Pager',exact:true}).innerText(),diagnostics:page.asrQA};
}
