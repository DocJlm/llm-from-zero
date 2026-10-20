async page => {
  await page.getByRole('navigation',{name:'相关讲解与实验',exact:true}).getByRole('link',{name:'把一句话连回它实际采用的证据',exact:true}).click();await page.waitForURL('**/labs/evidence-reading');
  const assets=[{"site": "/labs/116-evidence-reading/evidence-reading-v1.zip", "bytes": 16120, "sha256": "5a69b7905dfaf0d28b53746d6f65e0d2c00a4d3cb1332f76ba60eeca5946efe9", "members": ["LICENSE.md", "THIRD_PARTY_NOTICES.md", "labs/116-evidence-reading/README.md", "labs/116-evidence-reading/reading-task-v1.json", "labs/116-evidence-reading/my-reading-template.md", "labs/116-evidence-reading/reference-judgments-v1.json", "labs/116-evidence-reading/numeric-inputs-v1.json", "labs/116-evidence-reading/check_arithmetic_v1.py", "labs/116-evidence-reading/test_arithmetic_v1.py", "labs/116-evidence-reading/results/reference-v1/arithmetic/report.json"]}, {"site": "/labs/116-evidence-reading/reading-task-v1.json", "source": "labs/116-evidence-reading/reading-task-v1.json", "bytes": 3503, "sha256": "a8a1521b92018c058adbddd6cb90f645eb8fd9bb215fd2fe47b9dc96d399bd86"}, {"site": "/labs/116-evidence-reading/my-reading-template.txt", "source": "labs/116-evidence-reading/my-reading-template.md", "bytes": 6142, "sha256": "fed97ba4283a48a96c8e294ad2640856c858f5d227ede5de02e5f3317c971495"}];
  const observed=await page.locator('.vp-doc a[href],.vp-doc img[src]').evaluateAll(es=>es.map(e=>e.getAttribute('href')||e.getAttribute('src')).filter(x=>x.includes('/labs/116-evidence-reading/')));
  const records=await page.evaluate(async assets=>{
    const out=[];
    for(const asset of assets){
      const url='/llm-from-zero'+asset.site,response=await fetch(url),bytes=await response.arrayBuffer();
      const sha256=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),x=>x.toString(16).padStart(2,'0')).join('');
      out.push({url,status:response.status,bytes:bytes.byteLength,sha256,passed:response.ok&&bytes.byteLength===asset.bytes&&sha256===asset.sha256});
    }
    return out;
  },assets);
  await page.locator('.vp-doc').getByRole('link',{name:'课程中的两个互动',exact:true}).click();await page.waitForURL('**/17-independent-research/reading-research-evidence');
  return {passed:records.every(r=>r.passed)&&observed.length===4&&observed.every(x=>x.startsWith('/llm-from-zero/labs/116-evidence-reading/')),observed,records,diagnostics:page.researchQA};
}
