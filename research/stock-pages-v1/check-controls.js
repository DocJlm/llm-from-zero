async page => {
  const origin = 'http://127.0.0.1:4265'
  const base = origin + '/llm-from-zero/zh-cn/'
  const check = (condition, label) => { if (!condition) throw new Error(label) }
  await page.context().grantPermissions(['clipboard-read','clipboard-write'],{origin})
  await page.setViewportSize({width:390,height:844})
  await page.goto(base+'models/codestral')
  await page.locator('.reading-toolbar').waitFor()
  const code = page.locator('.vp-doc div.language-python').first()
  const expected = await code.locator('pre code').innerText()
  await code.hover()
  await code.getByTitle('复制代码',{exact:true}).click()
  await page.waitForFunction(s => navigator.clipboard.readText().then(t => t.replace(/\r\n/g,'\n').trimEnd() === s.trimEnd()),expected)
  await page.goto(base+'labs/stock-infilling')
  await page.locator('.reading-toolbar').waitFor()
  await page.getByRole('button',{name:'目录',exact:true}).click()
  check((await page.locator('#VPSidebarNav').innerText()).includes('给库存函数补一个符号'),'mobile TOC')
  await page.keyboard.press('Escape')
  await page.setViewportSize({width:320,height:900})
  const lab = page.getByRole('region',{name:'库存函数补全实验'})
  const event = lab.getByLabel('库存事件'), model = lab.getByLabel('训练方式'), format = lab.getByLabel('提问顺序')
  check(await event.inputValue()==='入库' && await model.inputValue()==='mixed' && await format.inputValue()==='psm','initial state')
  await event.focus()
  await event.press('ArrowDown')
  check(await event.inputValue()==='退回仓库','keyboard change')
  await lab.locator('pre').getByText(/退回仓库/).waitFor()
  const focused = await event.evaluate(n => n===document.activeElement && getComputedStyle(n).outlineStyle!=='none')
  check(focused,'focus outline')
  const measured = await lab.evaluate(n => ({width:n.clientWidth,scroll:n.scrollWidth,font:getComputedStyle(document.documentElement).getPropertyValue('--ev-doc-font-size').trim()}))
  check(measured.width===measured.scroll && measured.font==='22px','320px geometry')
  await lab.locator('output').scrollIntoViewIfNeeded()
  await page.screenshot({path:'.references/stock-pages-v1/keyboard-320.png',animations:'disabled'})
  const cases = []
  for (const train of ['mixed','ordinary','prefix-first','suffix-first']) {
    await model.selectOption(train)
    for (const order of ['psm','spm','ar']) {
      await format.selectOption(order)
      for (const action of ['入库','退回仓库','出库','领走']) {
        await event.selectOption(action)
        const result = await lab.evaluate(n => {
          const dd = [...n.querySelectorAll('dd')].map(d=>[...d.querySelectorAll('code')].map(c=>JSON.parse(c.textContent)))
          return {source:n.querySelector('pre code').textContent,history:dd[0],symbols:dd[1],output:n.querySelector('output').innerText}
        })
        cases.push({train,order,action,...result})
      }
    }
  }
  return {copy:true,sidebar:true,keyboardEvent:true,focused,measured,cases}
}
