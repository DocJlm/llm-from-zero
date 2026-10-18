async page => {
  await page.getByRole('navigation',{name:'相关讲解与实验',exact:true}).getByRole('link',{name:'做一份能回看原件的证据笔记',exact:true}).click();await page.waitForURL('**/labs/multimodal-evidence-assistant');
  await page.evaluate(()=>scrollTo({top:0,behavior:'instant'}));
  await page.waitForFunction(()=>scrollY===0&&!Array.from(document.querySelectorAll('button')).some(e=>e.getAttribute('aria-label')?.includes('按回车回到顶部')&&e.getClientRects().length),{},{timeout:10000});
  const metrics=await page.evaluate(()=>({url:location.href,y:scrollY,viewport:innerWidth,width:document.documentElement.scrollWidth}));
  const extra=await page.evaluate(async()=>{const out=[];for(const name of ['SHA256SUMS.txt','ORIGIN.txt']){const r=await fetch('/llm-from-zero/labs/114-evidence/'+name);out.push({name,status:r.status,text:await r.text()})}return out});
  await page.screenshot({path:'output/playwright/evidence1618-formal/lab-desktop-settled.png'});
  return {passed:metrics.y===0&&metrics.width<=metrics.viewport&&extra.every(x=>x.status===200)&&Object.values(page.evidenceQA).every(a=>!a.length),metrics,extra,diagnostics:page.evidenceQA};
}
