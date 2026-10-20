async page => {
 const traces=[];
 await page.evaluate(()=>{
  window.__readingTrace=[];
  if(!window.__originalReadingScrollTo){window.__originalReadingScrollTo=window.scrollTo;window.scrollTo=function(...args){window.__readingTrace.push({time:performance.now(),args,stack:new Error().stack});return window.__originalReadingScrollTo.apply(this,args)}}
 });
 const progress=()=>page.getByRole('button',{name:/按回车回到顶部/});
 await progress().press('Enter');await page.waitForFunction(()=>scrollY===0,{},{timeout:3000});
 for(let i=0;i<3;i++){
  await page.evaluate(()=>window.scrollTo({top:6000,behavior:'instant'}));
  await page.waitForFunction(()=>{const b=JSON.parse(localStorage.getItem('llm0-reading-bookmark:'+location.pathname)||'null');return b&&b.scrollY===6000},{},{timeout:3000});
  await page.getByRole('navigation',{name:'Pager',exact:true}).getByRole('link',{name:'上一节 改进一种能力，同时检查付出了什么代价',exact:true}).click();await page.waitForURL('**/17-independent-research/capability-improvement-project');
  await page.getByRole('navigation',{name:'相关讲解与实验',exact:true}).getByRole('link',{name:'让学习助手在新材料上可靠工作',exact:true}).click();await page.waitForURL('**/17-independent-research/assistant-research-project');
  await page.evaluate(()=>{window.__readingTrace=[];window.scrollTo({top:6000,behavior:'instant'})});
  await progress().waitFor();await progress().press('Enter');
  await page.waitForFunction(()=>scrollY===0,{},{timeout:3000});await page.waitForTimeout(200);
  traces.push(await page.evaluate(()=>({y:scrollY,calls:window.__readingTrace})));
 }
 await page.evaluate(()=>{window.scrollTo=window.__originalReadingScrollTo;delete window.__originalReadingScrollTo});
 if(traces.some(t=>t.y!==0||t.calls.slice(1).some(c=>c.args[0]?.top===6000)))throw Error('pending restore overrode explicit top');
 return {passed:true,scope:'three real SPA return/key-top cases; queued restoration must not override explicit action',traces,observedReturnsToOldPosition:traces.filter(t=>t.y>100).length,diagnostics:page.assistantQA};
}
