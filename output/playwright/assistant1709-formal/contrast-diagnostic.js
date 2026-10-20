async page => {
 await page.setViewportSize({width:1280,height:960});
 if(!await page.evaluate(()=>document.documentElement.classList.contains('dark')))await page.getByRole('switch',{name:/切换为/}).click();
 const observed=await page.evaluate(()=>({accent:getComputedStyle(document.querySelector('.assistant-research')).getPropertyValue('--ar-accent'),warn:getComputedStyle(document.querySelector('.assistant-research')).getPropertyValue('--ar-warn'),
  rules:[...document.styleSheets].flatMap(s=>{try{return [...s.cssRules].map(r=>r.cssText)}catch{return []}}).filter(r=>r.includes('--ar-accent')&&r.includes('.dark'))}));
 return {passed:true,observed,diagnostics:page.assistantQA};
}
