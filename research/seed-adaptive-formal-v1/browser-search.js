async page => {
 const assert=(v,m)=>{if(!v)throw Error(m)},queries=[];
 await page.setViewportSize({width:1365,height:900});await page.getByRole('button',{name:'搜索教程',exact:true}).click();
 for(const [query,suffix,key]of [
  ['何时多想','/models/seed-adaptive#','Seed1.6'],['把预算','/papers/seed-adaptive#','原位置'],['信息查询实验','/labs/belief-query#','猜对'],
  ['两个看似一样','/models/seed-adaptive#','不确定'],['一张表不能只读','/papers/seed-adaptive#','最右边'],['查一盒','/labs/belief-query#','被截断']]){
  await page.getByRole('searchbox').fill('');await page.waitForFunction(()=>document.querySelectorAll('[role="option"]').length===0);await page.getByRole('searchbox').fill(query);
  await page.waitForFunction(({suffix,key})=>[...document.querySelectorAll('[role="option"] a')].some(a=>a.getAttribute('href')?.includes(suffix)&&a.textContent.includes(key)),{suffix,key});
  const links=await page.getByRole('option').getByRole('link').evaluateAll(xs=>xs.map(a=>({text:a.textContent,href:a.getAttribute('href')})));queries.push({query,rank:links.findIndex(a=>a.href.includes(suffix)&&a.text.includes(key))+1,links});
 }
 await page.screenshot({path:'output/playwright/seed-adaptive-formal-v2/search.png'});await page.getByRole('option').getByRole('link').filter({hasText:'被截断'}).first().click();await page.waitForURL(/labs\/belief-query#/);assert(page.url().includes('/labs/belief-query#'),'search landing');
 return {passed:true,queries,landing:page.url()};
}
