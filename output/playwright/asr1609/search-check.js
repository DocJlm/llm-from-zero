async page => {
 const checks=[];
 for(const query of ['从声音帧到一段转写','50364']){
  await page.getByRole('searchbox').fill(query);await page.waitForTimeout(650);
  const hits=page.locator('.VPLocalSearchBox a[href*="speech-recognition"]');await hits.first().waitFor({state:'visible'});
  const links=await hits.evaluateAll(es=>es.map(e=>({href:e.getAttribute('href'),text:e.textContent})));if(query==='50364'&&(!links[0].href.includes('#_7-2-')||links.length!==3))throw Error('body search has not settled');checks.push({query,links});
  await page.screenshot({path:'output/playwright/asr1609/search-'+(query==='50364'?'body':'title')+'.png',fullPage:false});
 }
 return{passed:true,checks,diagnostics:page.asrQA};
}
