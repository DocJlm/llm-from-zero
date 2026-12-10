async page => {
  const {asset,url,bytes,sha256}=__CONFIG__
  await page.goto('http://127.0.0.1:4268/llm-from-zero/zh-cn/course/10-finetuning/learning-from-a-teacher')
  const anchor=page.locator('main .vp-doc a[href$="/finetuning-experiments.zip"]').first()
  const link=await anchor.getAttribute('href')
  if(link!==url) throw Error('unexpected release destination '+link)
  let requests=0
  await page.context().route(url,async route=>{
    if(route.request().method()!=='GET')throw Error('unexpected attachment request')
    requests++
    await route.fulfill({path:asset,contentType:'application/zip',headers:{'access-control-allow-origin':'*'}})
  })
  const response=await anchor.evaluate(async element=>{
    const result=await fetch(element.href,{credentials:'omit',redirect:'error'})
    const bytes=await result.arrayBuffer()
    const hash=await crypto.subtle.digest('SHA-256',bytes)
    return {status:result.status,bytes:bytes.byteLength,sha256:Array.from(new Uint8Array(hash),v=>v.toString(16).padStart(2,'0')).join('')}
  })
  if(requests!==1 || response.status!==200 || response.bytes!==bytes || response.sha256!==sha256)throw Error('attachment mismatch')
  return {link,local_intercepted_requests:requests,response}
}
