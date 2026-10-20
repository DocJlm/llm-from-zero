async page => {
 await page.evaluate(()=>window.scrollTo({top:6000,behavior:'instant'}));
 await page.waitForFunction(()=>{const b=JSON.parse(localStorage.getItem('llm0-reading-bookmark:'+location.pathname)||'null');return b&&b.scrollY===6000},{},{timeout:3000});
 await page.getByRole('navigation',{name:'Pager',exact:true}).getByRole('link',{name:'上一节 改进一种能力，同时检查付出了什么代价',exact:true}).click();await page.waitForURL('**/17-independent-research/capability-improvement-project');
 await page.getByRole('navigation',{name:'相关讲解与实验',exact:true}).getByRole('link',{name:'让学习助手在新材料上可靠工作',exact:true}).click();await page.waitForURL('**/17-independent-research/assistant-research-project');
 await page.evaluate(()=>window.scrollTo({top:6000,behavior:'instant'}));
 const control=page.getByRole('button',{name:/按回车回到顶部/});await control.waitFor();const box=await control.boundingBox();
 await page.mouse.move(box.x+box.width/2,box.y+box.height/2);await page.mouse.down();
 await page.mouse.move(box.x+box.width/2,box.y+box.height/2-24,{steps:3});await page.mouse.up();
 await page.waitForTimeout(300);
 const observed=await page.evaluate(()=>({y:scrollY,bookmark:JSON.parse(localStorage.getItem('llm0-reading-bookmark:'+location.pathname)||'null')}));
 if(observed.y<100||Math.abs(observed.y-6000)<100||Math.abs(observed.bookmark.scrollY-observed.y)>2)throw Error('drag was overridden '+JSON.stringify(observed));
 return {passed:true,counts:{dragAfterRouteReturn:1},observed,diagnostics:page.assistantQA};
}
