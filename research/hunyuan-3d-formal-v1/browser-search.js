async page => {
 const assert=(v,m)=>{if(!v)throw Error(m)},queries=[];
 await page.setViewportSize({width:1365,height:900});await page.getByRole('button',{name:'搜索教程',exact:true}).click();
 const items=[['混元三维：绕到背面','/models/hunyuan-3d#','混元三维'],['读Hunyuan3D 1.0','/papers/hunyuan3d1#','1.0'],['读Hunyuan3D 2.0','/papers/hunyuan3d2#','2.0'],['读Hunyuan3D 2.1','/papers/hunyuan3d21#','2.1'],['读Hunyuan3D 2.5','/papers/hunyuan3d25#','2.5'],['正面有星，背面不复制星','/labs/star-surface#','正面有星'],['CPU至多GPU怎样保持同一实验','/labs/star-surface#','CPU至多GPU']];
 for(const [query,suffix,key] of items){
  await page.getByRole('searchbox').fill('');await page.waitForFunction(()=>document.querySelectorAll('[role="option"]').length===0);await page.getByRole('searchbox').fill(query);
  await page.waitForFunction(({suffix,key})=>[...document.querySelectorAll('[role="option"] a')].some(a=>a.getAttribute('href')?.includes(suffix)&&a.textContent.includes(key)),{suffix,key});
  const links=await page.getByRole('option').getByRole('link').evaluateAll(xs=>xs.map(a=>({text:a.textContent,href:a.getAttribute('href')})));queries.push({query,rank:links.findIndex(a=>a.href.includes(suffix)&&a.text.includes(key))+1,links});
 }
 await page.screenshot({path:'output/playwright/hunyuan-3d-formal/search.png'});await page.getByRole('option').getByRole('link').filter({hasText:'CPU至多GPU'}).first().click();await page.waitForURL(/labs\/star-surface#/);assert(page.url().includes('/labs/star-surface#'),'search navigation');return {passed:true,queries,landing:page.url()};
}
