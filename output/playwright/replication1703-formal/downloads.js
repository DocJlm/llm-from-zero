async page => {
  await page.getByRole('navigation',{name:'相关讲解与实验',exact:true}).getByRole('link',{name:'用固定实现检查一条有限结论',exact:true}).click();await page.waitForURL('**/labs/replication-target');
  const assets=[{"site": "/labs/117-replication-target/replication-target-v1.zip", "bytes": 23463, "sha256": "b722c3185d63b0d7e99f018bd5f44b3eefe20993e42db8bf793b6e81e92bceaf", "members": ["LICENSE.md", "THIRD_PARTY_NOTICES.md", "labs/117-replication-target/README.md", "labs/117-replication-target/difference-record-template.md", "labs/117-replication-target/fetch_source_v1.py", "labs/117-replication-target/fixture-v1.json", "labs/117-replication-target/oracle_v1.py", "labs/117-replication-target/protocol-v1.json", "labs/117-replication-target/replicate_v1.py", "labs/117-replication-target/test_contract_v1.py", "labs/117-replication-target/results/reference-v1/execution/report.json"]}, {"site": "/labs/117-replication-target/protocol-v1.json", "source": "labs/117-replication-target/protocol-v1.json", "bytes": 2182, "sha256": "ebe4401b5ba575b33ad7eb9530a009c10b33f26fe555ba9133568807813d5ef3"}, {"site": "/labs/117-replication-target/difference-record-template.txt", "source": "labs/117-replication-target/difference-record-template.md", "bytes": 1449, "sha256": "93938e67f430cf7617c169153a8f11da0a678def9d87a2964a8dd30710a91e65"}, {"site": "/labs/117-replication-target/SHA256SUMS.txt", "bytes": 272, "sha256": "454e9327b2d966b3eebd94ed55609890da9c5609e11a668032d47e28aec10246"}];
  const observed=await page.locator('.vp-doc a[href],.vp-doc img[src]').evaluateAll(es=>es.map(e=>e.getAttribute('href')||e.getAttribute('src')).filter(x=>x.includes('/labs/117-replication-target/')));
  const records=await page.evaluate(async assets=>{
    const out=[];
    for(const asset of assets){
      const url='/llm-from-zero'+asset.site,response=await fetch(url),bytes=await response.arrayBuffer();
      const sha256=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),x=>x.toString(16).padStart(2,'0')).join('');
      out.push({url,status:response.status,bytes:bytes.byteLength,sha256,passed:response.ok&&bytes.byteLength===asset.bytes&&sha256===asset.sha256});
    }
    return out;
  },assets);
  await page.locator('.vp-doc').getByRole('link',{name:'课程中的结果互动',exact:true}).click();await page.waitForURL('**/17-independent-research/reproducing-a-specific-claim');
  return {passed:records.every(r=>r.passed)&&observed.length===4&&observed.every(x=>x.startsWith('/llm-from-zero/labs/117-replication-target/')),observed,records,diagnostics:page.researchQA};
}
