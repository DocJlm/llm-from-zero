async page => {
 const html=await (await page.request.get(page.url())).text();
 return await page.evaluate(html=>{
  const before=new DOMParser().parseFromString(html,'text/html');
  const diffs=[];
  for(const live of document.querySelectorAll('.speech-lab')){
   const prior=before.querySelector('[data-asr-mode="'+live.dataset.asrMode+'"]');
   const a=prior.outerHTML,b=live.outerHTML;let i=0;while(i<Math.min(a.length,b.length)&&a[i]===b[i])i++;
   diffs.push({mode:live.dataset.asrMode,identical:a===b,firstDifference:i,server:a.slice(Math.max(0,i-200),i+300),client:b.slice(Math.max(0,i-200),i+300),textSame:prior.textContent===live.textContent});
  }
  return diffs;
 },html);
}
