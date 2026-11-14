async page => {
  const origin='http://127.0.0.1:4267', base=origin+'/llm-from-zero/zh-cn/'
  const check=(value,label)=>{if(!value) throw new Error(label)}
  await page.context().grantPermissions(['clipboard-read','clipboard-write'],{origin})
  await page.setViewportSize({width:390,height:844})
  await page.goto(base+'models/leanstral')
  const code=page.locator('.vp-doc div.language-python').first()
  const expected=await code.locator('pre code').innerText()
  await code.hover()
  await code.getByTitle('复制代码',{exact:true}).click()
  await page.waitForFunction(s=>navigator.clipboard.readText().then(t=>t.replace(/\r\n/g,'\n').trimEnd()===s.trimEnd()),expected)
  await page.goto(base+'labs/proof-contract')
  await page.locator('.reading-toolbar').waitFor()
  await page.getByRole('button',{name:'目录',exact:true}).click()
  check((await page.locator('#VPSidebarNav').innerText()).includes('票夹证明实验'),'mobile TOC')
  await page.keyboard.press('Escape')
  await page.setViewportSize({width:320,height:960})
  const lab=page.getByRole('region',{name:'票夹证明实验'})
  const select=lab.getByRole('combobox',{name:'候选提交',exact:true})
  const toggle=lab.getByRole('checkbox',{name:'允许反驳'})
  check(await select.inputValue()==='Counterexample' && !(await toggle.isChecked()),'initial case')
  await toggle.focus()
  await toggle.press('Space')
  check(await toggle.isChecked() && await lab.locator('output strong').innerText()==='通过核验','keyboard mode')
  const logPanel=lab.locator('details').nth(2)
  await logPanel.locator('summary').focus()
  await logPanel.locator('summary').press('Enter')
  check(await logPanel.getAttribute('open')!==null,'keyboard disclosure')
  await logPanel.locator('summary').press('Enter')
  await lab.locator('output').scrollIntoViewIfNeeded()
  await page.screenshot({path:'.references/proof-pages-v1/keyboard-320.png',animations:'disabled'})
  await select.selectOption('Correct')
  await select.selectOption('Counterexample')
  check(!(await toggle.isChecked()),'reset to strict mode on case change')
  const cases=[]
  for (const candidate of await select.locator('option').evaluateAll(ns=>ns.map(n=>n.value))) {
    await select.selectOption(candidate)
    for (const negation of candidate==='Counterexample'?[false,true]:[false]) {
      if (candidate==='Counterexample') await toggle.setChecked(negation)
      else check(await toggle.count()===0,'only expose recorded cases')
      const content=[]
      for (const panel of await lab.locator('details').all()) {
        await panel.locator('summary').click()
        content.push(await panel.locator('pre code').textContent())
        check(await lab.evaluate(n=>n.clientWidth+1>=n.scrollWidth && document.documentElement.scrollWidth===innerWidth),'expanded width '+candidate)
        await panel.locator('summary').click()
      }
      cases.push({candidate,negation,headline:await lab.locator('output strong').innerText(),
        codes:await lab.locator('output span').innerText(),target:await lab.locator('.proof-target').innerText(),content})
    }
  }
  return {clipboard:true,sidebar:true,keyboardMode:true,keyboardDisclosure:true,reset:true,cases}
}
