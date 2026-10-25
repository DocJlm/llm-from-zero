async page => {
 const assert=(v,m)=>{if(!v)throw Error(m)},queries=[];
 await page.setViewportSize({width:1365,height:900});await page.getByRole('button',{name:'搜索教程',exact:true}).click();
 const items=[['混元翻译模型','/models/hunyuan-mt#','混元翻译模型'],['多份译文怎样合成一份','/papers/hunyuan-mt1#','Hunyuan-MT'],['老师为什么要看学生','/papers/hy-mt15#','HY-MT1.5'],['先分组教','/papers/hy-mt2#','Hy-MT2'],['预约通知翻译','/labs/reservation-translation#','预约通知翻译'],['权重怎样真的进入四个位','/labs/reservation-translation#','四个位']];
 for(const [query,suffix,key] of items){
  await page.getByRole('searchbox').fill('');await page.waitForFunction(()=>document.querySelectorAll('[role="option"]').length===0);await page.getByRole('searchbox').fill(query);
  await page.waitForFunction(({suffix,key})=>[...document.querySelectorAll('[role="option"] a')].some(a=>a.getAttribute('href')?.includes(suffix)&&a.textContent.includes(key)),{suffix,key});
  const links=await page.getByRole('option').getByRole('link').evaluateAll(xs=>xs.map(a=>({text:a.textContent,href:a.getAttribute('href')})));queries.push({query,rank:links.findIndex(a=>a.href.includes(suffix)&&a.text.includes(key))+1,links});
 }
 await page.screenshot({path:'output/playwright/hunyuan-mt-formal/search.png'});await page.getByRole('option').getByRole('link').filter({hasText:'四个位'}).first().click();await page.waitForURL(/labs\/reservation-translation#/);assert(page.url().includes('/labs/reservation-translation#'),'search landing');return {passed:true,queries,landing:page.url()};
}
