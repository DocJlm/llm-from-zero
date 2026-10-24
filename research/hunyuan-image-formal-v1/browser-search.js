async page => {
 await page.setViewportSize({width:1365,height:900});await page.getByRole('button',{name:'搜索教程',exact:true}).click();const queries=[];
 for(const [query,suffix,key] of [['混元图像生成','/models/hunyuan-image#','混元图像'],['读HunyuanDiT','/papers/hunyuan-dit#','HunyuanDiT'],['读HunyuanImage 3.0','/papers/hunyuan-image30#','HunyuanImage'],['改一格','/labs/preserve-edits#','改一格'],['恢复成功','/labs/preserve-edits#','恢复成功']]){
  await page.getByRole('searchbox').fill('');await page.waitForFunction(()=>document.querySelectorAll('[role="option"]').length===0);await page.getByRole('searchbox').fill(query);
  await page.waitForFunction(({suffix,key})=>[...document.querySelectorAll('[role="option"] a')].some(a=>a.getAttribute('href')?.includes(suffix)&&a.textContent.includes(key)),{suffix,key});
  const links=await page.getByRole('option').getByRole('link').evaluateAll(as=>as.map(a=>({text:a.textContent,href:a.getAttribute('href')})));queries.push({query,rank:links.findIndex(x=>x.href.includes(suffix)&&x.text.includes(key))+1,links});
 }
 await page.screenshot({path:'output/playwright/hunyuan-image-formal/search-recovery.png'});await page.getByRole('option').getByRole('link').filter({hasText:'恢复成功'}).first().click();await page.waitForURL(/labs\/preserve-edits#/);
 return {passed:true,queries,landing:page.url()};
}
