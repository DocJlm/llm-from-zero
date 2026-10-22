async page => {
 const queries=[],screenshots=[]
 for(const [q,suffix,key,name] of [['多采一些答案','/labs/glmv-curriculum-sampling#','多采一些答案','lab'],['从看清一张图','/models/glmv#','从看清一张图','model']]){
  await page.getByRole('searchbox').fill(q)
  await page.waitForFunction(({suffix,key})=>{const a=document.querySelector('[role="option"] a');return a?.getAttribute('href')?.includes(suffix)&&a.textContent.includes(key)},{suffix,key})
  const value=await page.getByRole('searchbox').inputValue();if(value!==q)throw new Error('query input')
  const links=await page.getByRole('option').getByRole('link').evaluateAll(a=>a.map(x=>({text:x.textContent,href:x.getAttribute('href')})))
  const file='output/playwright/glmv-formal/search-'+name+'-v2.png';await page.screenshot({path:file});screenshots.push(file);queries.push({query:value,links})
 }
 await page.getByRole('searchbox').press('Escape')
 return {passed:true,queries,screenshots,wait_condition:'first result must match the new query target, not merely any prior result'}
}
