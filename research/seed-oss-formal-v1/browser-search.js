async page => {
 const assert=(v,m)=>{if(!v)throw Error(m)},queries=[];
 await page.setViewportSize({width:1365,height:900});await page.getByRole('button',{name:'搜索教程',exact:true}).click();
 for(const [query,suffix,key] of [
 ['隐藏宽度','/models/seed-oss#','Seed-OSS'],['从模型卡走到生成入口','/papers/seed-oss#','Seed-OSS'],['双计数器实验','/labs/two-counter#','双计数器'],['80个头','/models/seed-oss#','5120'],['顺着预算走到Jinja模板','/papers/seed-oss#','模板'],['输出写到文件','/labs/two-counter#','提交成功']]){
  await page.getByRole('searchbox').fill('');await page.waitForFunction(()=>document.querySelectorAll('[role="option"]').length===0);await page.getByRole('searchbox').fill(query);
  await page.waitForFunction(({suffix,key})=>[...document.querySelectorAll('[role="option"] a')].some(a=>a.getAttribute('href')?.includes(suffix)&&a.textContent.includes(key)),{suffix,key});
  const links=await page.getByRole('option').getByRole('link').evaluateAll(xs=>xs.map(a=>({text:a.textContent,href:a.getAttribute('href')})));queries.push({query,rank:links.findIndex(a=>a.href.includes(suffix)&&a.text.includes(key))+1,links});
 }
 await page.screenshot({path:'output/playwright/seed-oss-formal/search.png'});await page.getByRole('option').getByRole('link').filter({hasText:'提交成功'}).first().click();await page.waitForURL(/labs\/two-counter#/);
 assert(page.url().includes('/labs/two-counter#'),'search landing');return {passed:true,queries,landing:page.url()};
}
