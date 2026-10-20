async page => {
 const assets=[{"bytes": 39579954, "sha256": "6726fab79ad57686a0f66bbcfbcb73cd93a6f9922748a01462e4f5f304b33c48", "site": "/labs/123-assistant-research/assistant-research-v1.zip"}, {"bytes": 5234, "sha256": "19a522321072f8b1ba9fdcf9daedf0d1feedf73b7336255f5a9feccf5a5e4ab8", "site": "/labs/123-assistant-research/study-v1.json", "source": "labs/123-assistant-research/study-v1.json"}, {"bytes": 498191, "sha256": "77dc9446a14d3908263e10c52f97df6fb369f6511c43b67ea11a5d579c595dcd", "site": "/labs/123-assistant-research/research-plan-v4.json", "source": "labs/123-assistant-research/research-plan-v4/plan.json"}, {"bytes": 11373, "sha256": "6fc346bcc269d5a3d0feaf3c1989991b25dc2978a21c8747de90aafbac6a9924", "site": "/labs/123-assistant-research/research-report-v1.txt", "source": "labs/123-assistant-research/RESEARCH-REPORT-V1.md"}, {"bytes": 17460, "sha256": "d62b0abc59249896f70775ee47f2a43337bba1a46800a5a3ba1c531b3a084e26", "site": "/labs/123-assistant-research/resource-guide-v1.txt", "source": "labs/123-assistant-research/RESOURCE-GUIDE-V1.md"}, {"bytes": 437, "sha256": "c631cd3709cd3e9118ade38a39cde2ba178f02cf0bb18f9b826848f68d99559a", "site": "/labs/123-assistant-research/SHA256SUMS.txt"}];
 await page.getByRole('navigation',{name:'相关讲解与实验',exact:true}).getByRole('link',{name:'在新材料上比较取证策略，并保留完整任务账',exact:true}).click();await page.waitForURL('**/labs/assistant-research');
 if(!(await page.locator('.vp-doc').ariaSnapshot()).includes('Lab123完整读者包'))throw Error('reader package link missing');
 const observed=await page.locator('.vp-doc a[href]').evaluateAll(es=>es.map(e=>e.getAttribute('href')).filter(h=>h.includes('/labs/123-assistant-research/')));
 if(observed.length!==6||observed.some(h=>!h.startsWith('/llm-from-zero/labs/123-assistant-research/')))throw Error('download base path');
 const records=await page.evaluate(async assets=>{
  const result=[];
  for(const a of assets){const url='/llm-from-zero'+a.site,r=await fetch(url),b=await r.arrayBuffer(),sha256=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',b)),x=>x.toString(16).padStart(2,'0')).join('');result.push({url,status:r.status,bytes:b.byteLength,sha256,passed:r.ok&&b.byteLength===a.bytes&&sha256===a.sha256})}
  return result;
 },assets);
 if(!records.every(r=>r.passed))throw Error('HTTP bytes differ '+JSON.stringify(records));
 await page.evaluate(()=>window.scrollTo({top:0,behavior:'instant'}));await page.screenshot({path:'output/playwright/assistant1709-formal/final-lab-desktop.png',animations:'disabled'});
 await page.setViewportSize({width:390,height:844});
 await page.waitForFunction(()=>{const s=document.querySelector('.VPSidebar');return !s||getComputedStyle(s).display==='none'||s.getBoundingClientRect().right<=1},{},{timeout:5000});
 await page.evaluate(()=>window.scrollTo({top:0,behavior:'instant'}));await page.screenshot({path:'output/playwright/assistant1709-formal/final-lab-mobile.png',animations:'disabled'});
 const mobile=await page.evaluate(()=>({width:document.documentElement.scrollWidth,viewport:innerWidth}));if(mobile.width>mobile.viewport+1)throw Error('lab horizontal overflow');
 await page.setViewportSize({width:1280,height:960});await page.locator('.vp-doc').getByRole('link',{name:'课程互动',exact:true}).click();await page.waitForURL('**/17-independent-research/assistant-research-project');
 return {passed:true,counts:{downloads:records.length},observed,records,mobile,shots:['final-lab-desktop.png','final-lab-mobile.png'],diagnostics:page.assistantQA};
}