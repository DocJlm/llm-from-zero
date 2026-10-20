async page => {
  await page.getByRole('navigation',{name:'相关讲解与实验',exact:true}).getByRole('link',{name:'给没有达到预期的实验写证据笔记',exact:true}).click();await page.waitForURL('**/labs/failure-evidence');
  const assets=[{"site": "/labs/119-failure-evidence/failure-evidence-v1.zip", "bytes": 16527, "sha256": "f4631c4babebd1cd3d965d0e532061d04fc721926ff0d1ba05f1ee0bb477b186", "members": ["LICENSE.md", "THIRD_PARTY_NOTICES.md", "labs/119-failure-evidence/README.md", "labs/119-failure-evidence/normal-scenarios-v1.json", "labs/119-failure-evidence/archived-cases-v1.json", "labs/119-failure-evidence/failure-notebook-template.md", "labs/119-failure-evidence/interpret_v1.py", "labs/119-failure-evidence/test_interpret_v1.py", "labs/119-failure-evidence/results/reference-v1/execution/report.json", "START.txt", "SOURCES.txt"]}, {"site": "/labs/119-failure-evidence/normal-scenarios-v1.json", "source": "labs/119-failure-evidence/normal-scenarios-v1.json", "bytes": 1017, "sha256": "0798001e406107fe91a016649b08312c2400a9c7c7a16995d02425f2ebd84866"}, {"site": "/labs/119-failure-evidence/archived-cases-v1.json", "source": "labs/119-failure-evidence/archived-cases-v1.json", "bytes": 5048, "sha256": "d0c4c2947e99f19600bc2f222486293802ff3aa57dd0e38d3ae71a4363e92c20"}, {"site": "/labs/119-failure-evidence/failure-notebook-template.txt", "source": "labs/119-failure-evidence/failure-notebook-template.md", "bytes": 1632, "sha256": "be77c5168c88a320656d9989675c7b5a6e52c95b7492f54721cea1c487521239"}, {"site": "/labs/119-failure-evidence/SHA256SUMS.txt", "bytes": 366, "sha256": "4a3317ae56bff9d420bad1fd6986b0e9e1bb18a9911e9b69082138cce35cdbb2"}];
  const observed=await page.locator('.vp-doc a[href],.vp-doc img[src]').evaluateAll(es=>es.map(e=>e.getAttribute('href')||e.getAttribute('src')).filter(x=>x.includes('/labs/119-failure-evidence/')));
  const records=await page.evaluate(async assets=>{
    const out=[];
    for(const asset of assets){
      const url='/llm-from-zero'+asset.site,response=await fetch(url),bytes=await response.arrayBuffer();
      const sha256=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),x=>x.toString(16).padStart(2,'0')).join('');
      out.push({url,status:response.status,bytes:bytes.byteLength,sha256,passed:response.ok&&bytes.byteLength===asset.bytes&&sha256===asset.sha256});
    }
    return out;
  },assets);
  await page.locator('.vp-doc').getByRole('link',{name:'课程中的存档查看器',exact:true}).click();await page.waitForURL('**/17-independent-research/learning-from-failed-experiments');
  return {passed:records.every(r=>r.passed)&&observed.length===5&&observed.every(x=>x.startsWith('/llm-from-zero/labs/119-failure-evidence/')),observed,records,diagnostics:page.researchQA};
}
