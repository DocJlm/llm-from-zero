async page => {
 const assert=(v,m)=>{if(!v)throw Error(m)},queries=[];await page.setViewportSize({width:1365,height:900});await page.getByRole('button',{name:'搜索教程',exact:true}).click();
 for(const [query,suffix,key] of [['怎样挑教材','/models/seed-code#','Seed'],['教师标签','/papers/seed-coder#','Seed-Coder'],['从遮词到纠错','/papers/seed-diffusion#','Seed'],['打分','/models/seed-code#','教材'],['0.91','/papers/seed-coder#','1.37'],['2146token','/papers/seed-diffusion#','脚注']]){
  await page.getByRole('searchbox').fill('');await page.waitForFunction(()=>document.querySelectorAll('[role="option"]').length===0);await page.getByRole('searchbox').fill(query);
  await page.waitForFunction(({suffix,key})=>[...document.querySelectorAll('[role="option"] a')].some(a=>a.getAttribute('href')?.includes(suffix)&&a.textContent.includes(key)),{suffix,key});
  const links=await page.getByRole('option').getByRole('link').evaluateAll(xs=>xs.map(a=>({text:a.textContent,href:a.getAttribute('href')})));queries.push({query,rank:links.findIndex(a=>a.href.includes(suffix)&&a.text.includes(key))+1,links});
 }
 await page.screenshot({path:'output/playwright/seed-code-formal-v1/search.png'});await page.getByRole('option').getByRole('link').filter({hasText:'脚注'}).first().click();await page.waitForURL(/papers\/seed-diffusion#/);assert(page.url().includes('/papers/seed-diffusion#'),'landing');return {passed:true,queries,landing:page.url()};
}
