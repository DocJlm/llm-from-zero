async page => {
 const assets=[{"site": "/labs/124-research-reporting/research-reporting-v1.zip", "bytes": 163843, "sha256": "c39b7f86c9570ba36701aa63b4060c6b3385634f9656dbea75a787c441f16932"}, {"site": "/labs/124-research-reporting/report-example-v1.txt", "source": "labs/124-research-reporting/REPORT-EXAMPLE-V1.md", "bytes": 7330, "sha256": "e7648e164b6d55586107e462c1d4baecd430e3753454b0e3743fbbf57b4d6679"}, {"site": "/labs/124-research-reporting/documentation-examples-v1.txt", "source": "labs/124-research-reporting/DOCUMENTATION-EXAMPLES-V1.md", "bytes": 6829, "sha256": "c3cf944db8f96b93f8df6b0608f0d1faedcc9dc0fd51f8737aacae093e1ad217"}, {"site": "/labs/124-research-reporting/claims-v1.json", "source": "labs/124-research-reporting/claims-v1.json", "bytes": 3351, "sha256": "1798e0b466bb1e1c34e898fdaed969dd950c5fa26e511dbf08f6bfd579c8b7bb"}, {"site": "/labs/124-research-reporting/source-lock-v1.json", "source": "labs/124-research-reporting/source-lock-v1.json", "bytes": 2776, "sha256": "6977652f434010eb5e83b38e02c0a1ce65316f9b8750931158c3c3fbb7bc1aa1"}, {"site": "/labs/124-research-reporting/SHA256SUMS.txt", "bytes": 443, "sha256": "830c39bcdb7b750d900375d30aeec538bb9261b965dcf7406590c506677c5ed4"}];
 await page.getByRole('navigation',{name:'相关讲解与实验',exact:true}).getByRole('link',{name:'用真实记录修改一份研究报告',exact:true}).click();await page.waitForURL('**/labs/research-reporting');
 if(!(await page.locator('.vp-doc').ariaSnapshot()).includes('Lab124报告练习包'))throw Error('reader package link missing');
 const observed=await page.locator('.vp-doc a[href]').evaluateAll(es=>es.map(e=>e.getAttribute('href')).filter(h=>h.includes('/labs/124-research-reporting/')));
 if(observed.length!==6||observed.some(h=>!h.startsWith('/llm-from-zero/labs/124-research-reporting/')))throw Error('download base path');
 const records=await page.evaluate(async assets=>{
  const result=[];
  for(const a of assets){const url='/llm-from-zero'+a.site,r=await fetch(url),b=await r.arrayBuffer(),sha256=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',b)),x=>x.toString(16).padStart(2,'0')).join('');result.push({url,status:r.status,bytes:b.byteLength,sha256,passed:r.ok&&b.byteLength===a.bytes&&sha256===a.sha256})}
  return result;
 },assets);
 if(!records.every(r=>r.passed))throw Error('HTTP bytes differ '+JSON.stringify(records));
 await page.evaluate(()=>window.scrollTo({top:0,behavior:'instant'}));await page.screenshot({path:'output/playwright/reporting1710-formal/final-lab-desktop.png',animations:'disabled'});
 await page.setViewportSize({width:390,height:844});
 await page.waitForFunction(()=>{const s=document.querySelector('.VPSidebar');return !s||getComputedStyle(s).display==='none'||s.getBoundingClientRect().right<=1},{},{timeout:5000});
 await page.evaluate(()=>window.scrollTo({top:0,behavior:'instant'}));await page.screenshot({path:'output/playwright/reporting1710-formal/final-lab-mobile.png',animations:'disabled'});
 const mobile=await page.evaluate(()=>({width:document.documentElement.scrollWidth,viewport:innerWidth}));if(mobile.width>mobile.viewport+1)throw Error('lab horizontal overflow');
 await page.setViewportSize({width:1280,height:960});await page.locator('.vp-doc').getByRole('link',{name:'课程的分母互动',exact:true}).click();await page.waitForURL('**/17-independent-research/writing-research-reports');
 return {passed:true,counts:{downloads:records.length},observed,records,mobile,shots:['final-lab-desktop.png','final-lab-mobile.png'],diagnostics:page.reportingQA};
}