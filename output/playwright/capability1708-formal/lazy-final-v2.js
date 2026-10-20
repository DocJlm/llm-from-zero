async page => {
 const assert=(v,m)=>{if(!v)throw Error(m)}
 try{
  await page.goto('http://127.0.0.1:4197/llm-from-zero/zh-cn/course/17-independent-research/small-language-model-project')
  await page.waitForFunction(()=>document.querySelector('.vp-doc h1')?.textContent.startsWith('从原始语料训练一个能复查的小语言模型'))
  const before=await page.evaluate(()=>performance.getEntriesByType('resource').filter(x=>x.name.includes('CapabilityProjectLab')).map(x=>x.name))
  assert(before.length===0,'new viewer chunk should not load on previous chapter')
  await page.getByRole('navigation',{name:'相关讲解与实验',exact:true}).getByRole('link',{name:'改进一种能力，同时检查付出了什么代价',exact:true}).click()
  await page.waitForFunction(()=>document.querySelectorAll('.cap-lab').length===2)
  const after=await page.evaluate(()=>performance.getEntriesByType('resource').filter(x=>x.name.includes('CapabilityProjectLab')).map(x=>({name:x.name,transferSize:x.transferSize,decodedBodySize:x.decodedBodySize})))
  assert(after.length>=1,'viewer chunk requested on actual chapter')
  return {passed:true,before,after,diagnostics:page.capabilityQA}
 }catch(error){return {passed:false,error:String(error),diagnostics:page.capabilityQA}}
}
