async page => {
  const checks=[],assert=(v,m)=>{if(!v)throw Error(m)}
  try{
    await page.setViewportSize({width:1440,height:1000})
    for(const item of [
      {title:'Pythia：把模型的成长过程打开来看',route:'/models/pythia'},
      {title:'带读 Pythia：把“看到了变化”与“知道为什么”分开',route:'/papers/pythia'}
    ]){
      const related=page.getByRole('navigation',{name:'相关讲解与实验',exact:true})
      assert((await related.ariaSnapshot()).includes(item.title),'related destination observed')
      await related.getByRole('link',{name:item.title,exact:true}).click()
      await page.waitForURL('**'+item.route)
      const back=page.getByRole('navigation',{name:'相关讲解与实验',exact:true})
      const snapshot=await back.ariaSnapshot()
      assert(snapshot.includes('从原始语料训练一个能复查的小语言模型'),'return relation')
      await back.getByRole('link',{name:'从原始语料训练一个能复查的小语言模型',exact:true}).click()
      await page.waitForURL('**/17-independent-research/small-language-model-project')
      checks.push({route:item.route,roundTrip:true,relatedSnapshot:snapshot})
    }
    return {passed:page.smallLmQA.errors.length===0&&page.smallLmQA.failedRequests.length===0&&page.smallLmQA.badResponses.length===0&&page.smallLmQA.console.every(m=>m.type==='warning'&&m.text==="The resource http://127.0.0.1:4196/llm-from-zero/assets/inter-roman-latin.Di8DUHzh.woff2 was preloaded using link preload but not used within a few seconds from the window's load event. Please make sure it has an appropriate `as` value and it is preloaded intentionally."),checks,diagnostics:page.smallLmQA}
  }catch(e){return {passed:false,error:String(e),checks,diagnostics:page.smallLmQA}}
}