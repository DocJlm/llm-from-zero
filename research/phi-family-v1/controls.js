async page => {
  await page.goto('http://127.0.0.1:4267/llm-from-zero/zh-cn/labs/catalog-neighbors')
  await page.waitForFunction(()=>Boolean(document.querySelector('#app')?.__vue_app__?.config.globalProperties.$frontmatter.id))
  const root=page.getByRole('region',{name:'书架近邻实验'})
  const selectQ=root.getByRole('combobox',{name:'相似度阈值'})
  const selectE=root.getByRole('combobox',{name:'查看考核卡'})
  await root.locator('summary').press('Enter')
  const states=[]
  const thresholds=await selectQ.locator('option').allTextContents()
  const ids=await selectE.locator('option').evaluateAll(options=>options.map(o=>o.value))
  for(const q of thresholds){
    await selectQ.selectOption({value:q})
    for(const id of ids){
      await selectE.selectOption({value:id})
      const state=await root.evaluate(el=>({
        removed:el.querySelector('.neighbor-removed').innerText,
        near:el.querySelector('.neighbor-near').innerText, gold:el.querySelector('.neighbor-gold').innerText,
        words:[...el.querySelectorAll('.neighbor-card span')].map(n=>n.innerText),
        answers:[...el.querySelectorAll('.neighbor-answer')].map(n=>[n.querySelector('p').innerText,n.querySelector('small')?.innerText??'']),
        groups:[...el.querySelectorAll('tbody tr')].map(tr=>[...tr.cells].map(td=>td.innerText)),
        matches:[...el.querySelectorAll('details li')].map(li=>[...li.children].map(c=>c.innerText))
      }))
      states.push({q,id,...state})
    }
  }
  return states
}
