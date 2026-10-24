async page => {
 await page.setViewportSize({width:1365,height:1000});await page.emulateMedia({colorScheme:'light',reducedMotion:'reduce'});await page.getByRole('button',{name:'搜索教程',exact:true}).click();const queries=[],screenshots=[];
 for(const [query,suffix,key,name] of [
  ['混元文字视觉','/models/hunyuan-ocr#','混元文字视觉','model'],
  ['带读HunyuanOCR1.0','/papers/hunyuan-ocr10#','HunyuanOCR1.0','ocr10'],
  ['带读HunyuanOCR1.5','/papers/hunyuan-ocr15#','HunyuanOCR1.5','ocr15'],
  ['Lab150','/labs/faithful-cells#','Lab150','lab'],
  ['下载、运行和核对实际结果','/labs/faithful-cells#download','下载、运行','download'],
  ['从短诊断走向完整学习','/labs/faithful-cells#full-design','从短诊断','design']
 ]){
  await page.getByRole('searchbox').fill('');await page.waitForFunction(()=>document.querySelectorAll('[role="option"]').length===0);await page.getByRole('searchbox').fill(query);
  await page.waitForFunction(({suffix,key})=>[...document.querySelectorAll('[role="option"] a')].some(a=>a.getAttribute('href')?.includes(suffix)&&a.textContent.includes(key)),{suffix,key});
  const links=await page.getByRole('option').getByRole('link').evaluateAll(as=>as.map(a=>({text:a.textContent,href:a.getAttribute('href')})));queries.push({query,rank:links.findIndex(x=>x.href.includes(suffix)&&x.text.includes(key))+1,links});
  if(['ocr15','design'].includes(name)){const file='output/playwright/hunyuan-ocr-formal/search-'+name+'-v1.png';await page.screenshot({path:file,animations:'disabled'});screenshots.push(file)}
 }
 await page.getByRole('option').getByRole('link').filter({hasText:'从短诊断走向完整学习'}).first().click();
 await page.waitForFunction(()=>location.pathname.endsWith('/labs/faithful-cells')&&location.hash==='#full-design');await page.waitForFunction(()=>{const r=document.getElementById('full-design').getBoundingClientRect();return r.top>=0&&r.top<400});
 return {passed:true,queries,landing:page.url(),screenshots};
}
