async page=>{
  const visits=[]
  for(const port of [4333,4334]){
    const base='http://127.0.0.1:'+port+'/llm-from-zero/'
    await page.goto(base+'zh-cn/resources/#lab-package-notices')
    await page.waitForFunction(()=>!!document.querySelector('#app')?.__vue_app__)
    const link=page.getByRole('link',{name:'实验包来源与许可查找表',exact:true})
    const [res]=await Promise.all([page.waitForResponse(r=>r.url()===base+'notices/experiment-packages.txt'),link.click()])
    await page.waitForURL(base+'notices/experiment-packages.txt')
    await page.waitForLoadState('load')
    const state=await page.evaluate(()=>({encoding:document.characterSet,plain:document.contentType,
      title:document.body.innerText.includes('实验下载包来源与许可查找表'),
      ascii:document.body.innerText.includes('shop-count-v1.zip'),entries:document.body.innerText.split('◆ ').length-1}))
    visits.push({port,mime:res.headers()['content-type'],...state})
  }
  return {visits}
}
