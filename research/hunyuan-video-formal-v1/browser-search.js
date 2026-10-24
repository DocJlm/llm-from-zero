async page => {
 const assert=(v,m)=>{if(!v)throw Error(m)},queries=[];
 await page.setViewportSize({width:1365,height:900});await page.getByRole('button',{name:'搜索教程',exact:true}).click();
 for(const [query,suffix,key] of [['混元视频','/models/hunyuan-video#','混元视频'],['读HunyuanVideo：','/papers/hunyuan-video#','读HunyuanVideo'],['读HunyuanVideo 1.5','/papers/hunyuan-video15#','1.5'],['让纸船按顺序转弯','/labs/turning-boat#','纸船'],['完整实验还要回答什么','/labs/turning-boat#','完整实验']]){
  await page.getByRole('searchbox').fill('');await page.waitForFunction(()=>document.querySelectorAll('[role="option"]').length===0);await page.getByRole('searchbox').fill(query);
  await page.waitForFunction(({suffix,key})=>[...document.querySelectorAll('[role="option"] a')].some(a=>a.getAttribute('href')?.includes(suffix)&&a.textContent.includes(key)),{suffix,key});
  const links=await page.getByRole('option').getByRole('link').evaluateAll(as=>as.map(a=>({text:a.textContent,href:a.getAttribute('href')})));queries.push({query,rank:links.findIndex(x=>x.href.includes(suffix)&&x.text.includes(key))+1,links});
 }
 await page.screenshot({path:'output/playwright/hunyuan-video-formal/search.png'});await page.getByRole('option').getByRole('link').filter({hasText:'完整实验'}).first().click();await page.waitForURL(/labs\/turning-boat#/);
 assert(page.url().includes('/labs/turning-boat#'),'search click');return {passed:true,queries,landing:page.url()};
}
