async page=>{
  await page.goto('http://127.0.0.1:4267/llm-from-zero/zh-cn/labs/notice-reranking')
  await page.waitForFunction(()=>Boolean(document.querySelector('#app')?.__vue_app__?.config.globalProperties.$frontmatter.id))
  const root=page.getByRole('region',{name:'失物公告重排实验'})
  const box=name=>root.getByRole('combobox',{name})
  await box('重排器').waitFor()
  await root.locator('summary').press('Enter')
  const out=[]
  for(const model of ['base','v2-m3']){
    await box('重排器').selectOption(model)
    for(const q of ['Q1','Q2']){
      await box(/^问题/).selectOption(q)
      for(const layout of ['front','tail']){
        await box('独有说明的位置').selectOption(layout)
        for(const cap of [48,256]){
          await box('整对输入上限').selectOption(String(cap))
          for(const d of ['A','B','C','D']){
            await box('检查公告').selectOption(d)
            out.push(await root.evaluate((e,args)=>({...args,
              texts:['summary','original','visible','length','same','numbers','ids'].map(k=>e.querySelector('.notice-'+k).innerText),
              ranks:[...e.querySelectorAll('.notice-ranking li')].map(x=>x.innerText)
            }),{model,q,layout,cap,d}))
          }
        }
      }
    }
  }
  return out
}
