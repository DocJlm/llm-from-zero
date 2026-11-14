async page=>{
  await page.goto('http://127.0.0.1:4267/llm-from-zero/zh-cn/labs/reading-room-retrieval')
  await page.waitForFunction(()=>Boolean(document.querySelector('#app')?.__vue_app__?.config.globalProperties.$frontmatter.id))
  const root=page.getByRole('region',{name:'阅览室检索实验'})
  const query=root.getByRole('combobox',{name:'读者问题'})
  const pool=root.getByRole('combobox',{name:'先取候选'})
  const mode=root.getByRole('combobox',{name:'再按什么排序'})
  const detail=root.getByRole('combobox',{name:'核对单张告示'})
  await query.waitFor()
  const values=select=>select.locator('option').evaluateAll(opts=>opts.map(o=>o.value))
  const states=[], pairs=[]
  for(const summary of await root.locator('details summary').all()) await summary.press('Enter')
  for(const q of await values(query)){
    await query.selectOption(q)
    for(const d of await values(detail)){
      await detail.selectOption(d)
      pairs.push(await root.evaluate((e,{q,d})=>({
        q,d,doc:e.querySelector('.rr-document').innerText,query:e.querySelector('.rr-question').innerText,
        scores:[...e.querySelectorAll('dd')].map(n=>n.innerText),
        common:[...e.querySelectorAll('.rr-common li')].map(n=>n.innerText),
        empty:e.querySelector('.rr-empty')?.innerText??'',
        winners:[...e.querySelectorAll('.rr-winners li')].map(n=>n.innerText)
      }),{q,d}))
    }
    for(const p of await values(pool)){
      await pool.selectOption(p)
      for(const m of await values(mode)){
        await mode.selectOption(m)
        states.push(await root.evaluate((e,{q,p,m})=>({
          q,p,m,line:e.querySelector('.rr-result').innerText,
          ranks:[...e.querySelectorAll('.rr-ranking li')].map(li=>[...li.children].map(c=>c.innerText))
        }),{q,p,m}))
      }
    }
  }
  return {states,pairs}
}
