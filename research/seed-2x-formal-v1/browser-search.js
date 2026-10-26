async page => {
 const assert=(v,m)=>{if(!v)throw Error(m)},queries=[];
 await page.setViewportSize({width:1365,height:900});await page.getByRole('button',{name:'搜索教程',exact:true}).click();
 for(const [query,suffix,key]of [['交付一件事','/models/seed-2x-agents#','Seed'],['把分数接回','/papers/seed-2x-evidence#','交付'],['多看一眼','/models/seed-2x-agents#','多想'],['评分器对齐','/papers/seed-2x-evidence#','总分']]){
  await page.getByRole('searchbox').fill('');await page.waitForFunction(()=>document.querySelectorAll('[role="option"]').length===0);await page.getByRole('searchbox').fill(query);
  await page.waitForFunction(({suffix,key})=>[...document.querySelectorAll('[role="option"] a')].some(a=>a.getAttribute('href')?.includes(suffix)&&a.textContent.includes(key)),{suffix,key});
  const links=await page.getByRole('option').getByRole('link').evaluateAll(xs=>xs.map(a=>({text:a.textContent,href:a.getAttribute('href')})));queries.push({query,rank:links.findIndex(a=>a.href.includes(suffix)&&a.text.includes(key))+1,links});
 }
 await page.screenshot({path:'output/playwright/seed-2x-formal-v1/search.png'});await page.getByRole('option').getByRole('link').filter({hasText:'总分'}).first().click();await page.waitForURL(/papers\/seed-2x-evidence#/);assert(page.url().includes('/papers/seed-2x-evidence#'),'search landing');
 return {passed:true,queries,landing:page.url()};
}
