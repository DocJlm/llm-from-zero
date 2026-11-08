async page => {
  const origin = 'http://127.0.0.1:4266'
  const base = origin + '/llm-from-zero/zh-cn/'
  const check = (ok,label) => { if (!ok) throw new Error(label) }
  await page.context().grantPermissions(['clipboard-read','clipboard-write'], {origin})
  await page.setViewportSize({width:390,height:844})
  await page.goto(base+'models/devstral')
  const code = page.locator('.vp-doc div.language-python').first()
  const expected = await code.locator('pre code').innerText()
  await code.hover()
  await code.getByTitle('复制代码',{exact:true}).click()
  await page.waitForFunction(s=>navigator.clipboard.readText().then(t=>t.replace(/\r\n/g,'\n').trimEnd()===s.trimEnd()),expected)
  await page.goto(base+'labs/repair-submissions')
  await page.locator('.reading-toolbar').waitFor()
  await page.getByRole('button',{name:'目录',exact:true}).click()
  check((await page.locator('#VPSidebarNav').innerText()).includes('该交哪份补丁'),'mobile TOC')
  await page.keyboard.press('Escape')
  await page.setViewportSize({width:320,height:960})
  const lab = page.getByRole('region',{name:'补丁交付实验'})
  const question = lab.getByRole('combobox',{name:'问题',exact:true})
  const rule = lab.getByRole('combobox',{name:'计分规则',exact:true})
  check(await question.inputValue()==='ticket-order' && await rule.inputValue()==='delivered_resolved','initial state')
  const detail = lab.locator('details').first()
  await detail.locator('summary').focus()
  await detail.locator('summary').press('Enter')
  check(await detail.getAttribute('open') !== null,'keyboard disclosure')
  const width = await lab.evaluate(n=>[n.clientWidth,n.scrollWidth])
  check(width[1] <= width[0]+1,'overflow with open diff')
  await detail.locator('summary').press('Enter')
  await rule.focus()
  await rule.press('ArrowDown')
  check(await rule.inputValue()==='any_in_consumed','keyboard selection')
  check(await rule.evaluate(n=>getComputedStyle(n).outlineStyle!=='none'),'focus')
  await lab.locator('output').scrollIntoViewIfNeeded()
  await page.screenshot({path:'.references/repair-pages-v1/keyboard-320.png',animations:'disabled'})
  const cases = [], attempts = []
  for (const issue of await question.locator('option').evaluateAll(nodes=>nodes.map(n=>n.value))) {
    await question.selectOption(issue)
    for(const choice of await rule.locator('option').evaluateAll(nodes=>nodes.map(n=>n.value))) {
      await rule.selectOption(choice)
      cases.push({issue,rule:choice,headline:await lab.locator('output strong').innerText(),text:await lab.locator('output span').innerText()})
    }
    for (const [i, d] of (await lab.locator('details').all()).entries()) {
      await d.locator('summary').click()
      const result=await d.evaluate(n=>({
        summary:n.querySelector('summary').innerText, diff:n.querySelector('pre')?.textContent ?? '',
        tests:[...n.querySelectorAll('li')].map(t=>({label:t.innerText.split('\n')[0],values:[...t.querySelectorAll('code')].map(c=>JSON.parse(c.textContent))}))
      }))
      attempts.push({issue,number:i+1,...result})
      check(await lab.evaluate(n=>n.clientWidth+1>=n.scrollWidth),'open detail width '+issue)
      await d.locator('summary').click()
    }
  }
  return {clipboard:true,sidebar:true,keyboardDisclosure:true,keyboardSelection:true,width,cases,attempts}
}
