async page => {
  await page.goto('http://127.0.0.1:4267/llm-from-zero/zh-cn/labs/card-ballots')
  await page.waitForFunction(() => Boolean(document.querySelector('#app')?.__vue_app__?.config.globalProperties.$frontmatter.id))
  const root = page.getByRole('region',{name:'展牌答签实验'})
  const kSelect = root.getByRole('combobox',{name:'每次抽几张签'})
  const rules = root.getByRole('combobox',{name:'怎样交卷'})
  const cards = root.getByRole('combobox',{name:'查看哪张展牌'})
  const pick = root.getByRole('combobox',{name:'检查哪组登记槽'})
  await root.locator('summary').press('Enter')
  const states=[]
  for(const k of [1,2,3,4,5]){
    await kSelect.selectOption(String(k))
    if(await pick.inputValue()!=='0') throw Error('Group did not reset')
    const groups=await pick.locator('option').allInnerTexts()
    for(const rule of ['first','vote']){
      await rules.selectOption(rule)
      for(let card=0;card<6;card++){
        await cards.selectOption(String(card))
        const summary=await root.evaluate(el=>({
          record:el.querySelector('.ballot-record').innerText, totals:el.querySelector('.ballot-totals').innerText,
          rates:[...el.querySelectorAll('tbody tr')].map(r=>[...r.cells].map(c=>c.innerText)), open:el.querySelector('details').open
        }))
        const draws=[]
        for(let i=0;i<groups.length;i++){
          await pick.selectOption({value:String(i)})
          if(await pick.inputValue()!==String(i)) throw Error('Incorrect drawing selected')
          draws.push(await root.locator('.ballot-draw').innerText())
        }
        states.push({k,rule,card,groups,draws,...summary})
      }
    }
  }
  for(const width of [320,390]){
    await page.setViewportSize({width,height:900})
    const good=await root.locator('tbody td').evaluateAll(cells=>cells.every(cell=>{
      const range=document.createRange()
      range.selectNodeContents(cell)
      return range.getClientRects().length===1 && cell.scrollWidth<=cell.clientWidth+1
    }))
    if(!good) throw Error('Clipped fraction at '+width)
  }
  return states
}
