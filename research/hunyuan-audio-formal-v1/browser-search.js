async page => {
 const assert=(v,m)=>{if(!v)throw Error(m)},queries=[];
 await page.setViewportSize({width:1365,height:900});await page.getByRole('button',{name:'搜索教程',exact:true}).click();
 const items=[['混元声音：对齐时刻','/models/hunyuan-audio#','混元声音'],['读HunyuanVideo-Foley','/papers/hunyuan-foley#','Foley'],['读AuK：该改的改了','/papers/hunyuan-auk#','AuK'],['敲对拍点，保留背景','/labs/beat-preservation#','敲对拍点'],['完整学习计划与六个练习','/labs/beat-preservation#','完整学习']];
 for(const [query,suffix,key] of items){
  await page.getByRole('searchbox').fill('');await page.waitForFunction(()=>document.querySelectorAll('[role="option"]').length===0);await page.getByRole('searchbox').fill(query);
  await page.waitForFunction(({suffix,key})=>[...document.querySelectorAll('[role="option"] a')].some(a=>a.getAttribute('href')?.includes(suffix)&&a.textContent.includes(key)),{suffix,key});
  const links=await page.getByRole('option').getByRole('link').evaluateAll(xs=>xs.map(a=>({text:a.textContent,href:a.getAttribute('href')})));queries.push({query,rank:links.findIndex(a=>a.href.includes(suffix)&&a.text.includes(key))+1,links});
 }
 await page.screenshot({path:'output/playwright/hunyuan-audio-formal/search.png'});await page.getByRole('option').getByRole('link').filter({hasText:'完整学习'}).first().click();await page.waitForURL(/labs\/beat-preservation#/);assert(page.url().includes('/labs/beat-preservation#'),'search navigation');return {passed:true,queries,landing:page.url()};
}
