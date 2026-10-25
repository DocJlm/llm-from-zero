async page => {
 const assert=(v,m)=>{if(!v)throw Error(m)},queries=[];
 await page.setViewportSize({width:1365,height:900});await page.getByRole('button',{name:'搜索教程',exact:true}).click();
 for(const [query,suffix,key] of [
  ['长推理先要有可信的反馈','/models/seed-thinking#','Seed1.5'],['把奖励、优势和采样成本逐项对上','/papers/seed-thinking#','Seed1.5'],
  ['仓库路线实验','/labs/warehouse-route#','仓库'],['一次只激活20B','/models/seed-thinking#','20B'],
  ['上界放宽后','/papers/seed-thinking#','截断'],['半条路线怎样跨版本继续','/labs/warehouse-route#','半条路线']]){
  await page.getByRole('searchbox').fill('');await page.waitForFunction(()=>document.querySelectorAll('[role="option"]').length===0);await page.getByRole('searchbox').fill(query);
  await page.waitForFunction(({suffix,key})=>[...document.querySelectorAll('[role="option"] a')].some(a=>a.getAttribute('href')?.includes(suffix)&&a.textContent.includes(key)),{suffix,key});
  const links=await page.getByRole('option').getByRole('link').evaluateAll(xs=>xs.map(a=>({text:a.textContent,href:a.getAttribute('href')})));queries.push({query,rank:links.findIndex(a=>a.href.includes(suffix)&&a.text.includes(key))+1,links});
 }
 await page.screenshot({path:'output/playwright/seed-formal/search.png'});await page.getByRole('option').getByRole('link').filter({hasText:'半条路线'}).first().click();await page.waitForURL(/labs\/warehouse-route#/);
 assert(page.url().includes('/labs/warehouse-route#'),'search landing');return {passed:true,queries,landing:page.url()};
}
