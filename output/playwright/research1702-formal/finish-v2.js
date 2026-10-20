async page => {
  const assert=(v,m)=>{if(!v)throw Error(m)},checks=[]
  try{
    assert(page.url().endsWith('/labs/evidence-reading'),'resume on lab after retained first check')
    const href=await page.locator('.vp-doc').getByRole('link',{name:'文件校验值',exact:true}).getAttribute('href')
    const file=await page.evaluate(async url=>{
      const response=await fetch(url),bytes=await response.arrayBuffer(),text=new TextDecoder().decode(bytes)
      const sha256=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),x=>x.toString(16).padStart(2,'0')).join('')
      return {status:response.status,bytes:bytes.byteLength,sha256,CRLF:(text.match(/\r\n/g)||[]).length,text}
    },href)
    assert(file.status===200&&file.bytes===270&&file.sha256==='0144920d9846a0ffd2fceb77fbaa9819d31bab2a993603c4f1c2d8f7b8ea32e4','exact checksum file bytes')
    checks.push({checksumDownload:file,previousFailure:'first check assumed LF; actual file and served bytes have three CRLF endings'})
    const buttons=await page.locator('.vp-doc .language-powershell button').evaluateAll(es=>es.map(e=>({title:e.title,ariaLabel:e.getAttribute('aria-label'),className:e.className})))
    checks.push({commandButtons:buttons})
    await page.locator('.vp-doc').getByRole('link',{name:'课程中的两个互动',exact:true}).click();await page.waitForURL('**/17-independent-research/reading-research-evidence')
    return {passed:Object.values(page.researchQA).every(a=>!a.length),checks,diagnostics:page.researchQA}
  }catch(e){return {passed:false,error:String(e),checks,diagnostics:page.researchQA}}
}
