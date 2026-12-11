async page => {
  const errors = []
  const visits = []
  page.on('pageerror', error => errors.push(error.message))
  const check = (ok, label) => { if (!ok) throw Error(JSON.stringify(label)) }
  for (const port of [4292, 4293]) {
    const root = 'http://127.0.0.1:'+port+'/llm-from-zero/'
    for (const width of [320, 390, 1280]) {
      await page.setViewportSize({width, height:900})
      await page.goto(root+'zh-cn/course/06-transformer/causal-attention')
      const main = page.locator('main .vp-doc')
      await main.getByRole('link', {name:'读图 1 并手算四个位置',exact:true}).click()
      await page.waitForURL('**/papers/bert')
      const scores = main.locator('table').filter({hasText:'起点分'})
      check((await scores.innerText()).includes('终点分'),'paper score table')
      await main.getByRole('link',{name:'运行这道例题',exact:true}).click()
      await page.waitForURL('**/labs/answer-windows#endpoint-pair')
      const region = page.getByRole('region',{name:'移动取件码的阅读窗口'})
      const slider = region.getByRole('slider')
      for (const step of [7,5,1,7]) {
        await slider.press('End')
        for(let i=7;i>step;i--) await slider.press('ArrowLeft')
        const count = await region.locator('li').count()
        const whole = await region.locator('li .whole').count()
        check(await slider.inputValue()===String(step) && count===Math.ceil(10/step),'stride '+step)
        check(whole===(step===7?0:step===5?1:6),{step,whole})
        const bounds=await region.evaluate(el=>{
          const box=el.getBoundingClientRect()
          return [box.left,box.right,el.scrollWidth,el.clientWidth,document.documentElement.clientWidth]
        })
        check(bounds[0]>=-1 && bounds[1]<=bounds[4]+1 && bounds[2]<=bounds[3]+1,{width,bounds})
      }
      const outcome = main.locator('table').filter({hasText:'移动记录，两端全对'})
      const rows=await outcome.locator('tbody tr').evaluateAll(tr=>tr.map(t=>Array.from(t.cells,c=>c.innerText)))
      check(rows.length===6 && rows[1].slice(-3).join('/')==='81/109/3' && rows[5].slice(-3).join('/')==='86/103/4',rows)
      const question=main.getByText('一个模型总选第三行，为什么还能答对 100 次？',{exact:true})
      await question.focus()
      await question.press('Enter')
      const disclosure=question.locator('xpath=ancestor::details[1]')
      check(await disclosure.evaluate(el=>el.open) && (await disclosure.innerText()).includes('500 次里答对 100 次'),'heldout question')
      await question.press('Enter')
      check(!await disclosure.evaluate(el=>el.open),'closed answer')
      const fileLink=main.getByRole('link',{name:'取件卡与滑窗实验包',exact:true})
      const [file]=await Promise.all([page.waitForEvent('download'),fileLink.click()])
      check(await file.failure()===null && file.suggestedFilename()==='answer-windows.zip','file')
      await file.delete()
      await page.goto(root+'zh-cn/course/15-applications/traceable-index')
      await main.getByRole('link',{name:'移动阅读窗口',exact:true}).click()
      await page.waitForURL('**/labs/answer-windows#move-window')
      check(await slider.inputValue()==='7','reopened demonstration')
      await main.getByRole('link',{name:'BGE 的告示重排',exact:true}).click()
      await page.waitForURL('**/models/bge')
      await main.getByRole('link',{name:'手算抽取式问答',exact:true}).click()
      await page.waitForURL('**/papers/bert')
      await main.getByRole('link',{name:'BGE 的告示重排',exact:true}).click()
      await main.getByRole('link',{name:'移动取件码的阅读窗口',exact:true}).click()
      await page.waitForURL('**/labs/answer-windows#move-window')
      visits.push({width,port,steps:[7,5,1,7],trainingRows:rows.length,keyboardAnswer:true,family:'models/bge',download:file.suggestedFilename()})
    }
  }
  check(errors.length===0,errors)
  return {visits,errors}
}
