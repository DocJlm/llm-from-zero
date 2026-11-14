async page => {
  const base='http://127.0.0.1:4267/llm-from-zero/zh-cn/course/08-data-pretraining/'
  const states=[]
  const errors=[]
  page.on('pageerror',e=>errors.push(e.message))
  const downloads=[]
  for (const width of [390,1280]) {
    await page.setViewportSize({width,height:850})
    await page.goto(base+'data-cleaning-dedup')
    const widget=page.locator('.dedup-pair')
    await page.waitForFunction(()=>document.querySelector('#app')?.__vue_app__?.config.globalProperties.$frontmatter.order===802)
    const select=widget.getByRole('combobox',{name:'对照样本'})
    const range=widget.getByRole('slider',{name:'近重复阈值'})
    const detail=widget.locator('details')
    for (const index of [0,1,2]) {
      await select.selectOption(String(index))
      const texts=await widget.locator('.texts p').allTextContents()
      await detail.locator('summary').press('Enter')
      const exclusive=await detail.locator('p').allTextContents()
      await detail.locator('summary').press('Enter')
      const decisions=await range.evaluate(async input=>{
        const lab=input.closest('section')
        const values=[]
        for (let i=1;i<=100;i++) {
          input.value=String(i)
          input.dispatchEvent(new Event('input',{bubbles:true}))
          await Promise.resolve()
          if (Number(lab.querySelector('output').textContent.replace('%',''))!==i) throw Error('Stale threshold')
          values.push(lab.querySelector('[role=status]').textContent.trim())
        }
        return values
      })
      states.push({width,index,texts,exclusive,decisions,score:await widget.locator('.score').innerText()})
    }
    await select.selectOption('0')
    await range.fill('85')
    await range.focus()
    await range.press('ArrowRight')
    if (await range.inputValue()!=='86') throw Error('Keyboard threshold did not move')
    await range.press('ArrowLeft')
    if (await range.inputValue()!=='85') throw Error('Keyboard threshold did not return')
    if (await widget.evaluate(el=>el.scrollWidth>el.clientWidth+1)) throw Error('Widget spills outside mobile width')
    if (width===390) {
      await widget.screenshot({path:ARTIFACT_DIR+'/dedup-390.png'})
      const [download]=await Promise.all([page.waitForEvent('download'),page.locator('.vp-doc a[href$="/data-pretraining.zip"]').first().click()])
      await download.saveAs(ARTIFACT_DIR+'/'+download.suggestedFilename())
      downloads.push(download.suggestedFilename())
    }
  }
  if (errors.length) throw Error(JSON.stringify(errors))
  return {states,downloads,errors}
}
