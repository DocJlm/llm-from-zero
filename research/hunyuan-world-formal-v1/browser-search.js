async page => {
 const assert=(v,m)=>{if(!v)throw Error(m)},queries=[];
 await page.setViewportSize({width:1365,height:900});await page.getByRole('button',{name:'搜索教程',exact:true}).click();
 const items=[['混元世界：从一张照片','/models/hunyuan-world#','混元世界'],['HunyuanWorld 1.0：把全景','/papers/hunyuan-world1#','1.0'],['WorldMirror：相机和深度','/papers/worldmirror#','WorldMirror'],['WorldPlay：转身回来','/papers/worldplay#','WorldPlay'],['HY-World 2.0：怎样让多个','/papers/hunyuan-world2#','2.0'],['门后还有什么：观察','/labs/doorway-world#','门后还有什么'],['可恢复队列与CPU至多GPU设计','/labs/doorway-world#','可恢复队列']];
 for(const [query,suffix,key] of items){
  await page.getByRole('searchbox').fill('');await page.waitForFunction(()=>document.querySelectorAll('[role="option"]').length===0);await page.getByRole('searchbox').fill(query);
  await page.waitForFunction(({suffix,key})=>[...document.querySelectorAll('[role="option"] a')].some(a=>a.getAttribute('href')?.includes(suffix)&&a.textContent.includes(key)),{suffix,key});
  const links=await page.getByRole('option').getByRole('link').evaluateAll(xs=>xs.map(a=>({text:a.textContent,href:a.getAttribute('href')})));queries.push({query,rank:links.findIndex(a=>a.href.includes(suffix)&&a.text.includes(key))+1,links});
 }
 await page.screenshot({path:'output/playwright/hunyuan-world-formal/search.png'});await page.getByRole('option').getByRole('link').filter({hasText:'可恢复队列'}).first().click();await page.waitForURL(/labs\/doorway-world#/);assert(page.url().includes('/labs/doorway-world#'),'search landing');return {passed:true,queries,landing:page.url()};
}
