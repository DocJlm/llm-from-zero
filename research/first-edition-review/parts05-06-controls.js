async page => {
  const base='http://127.0.0.1:4267/llm-from-zero/zh-cn/course/'
  const errors=[]
  page.on('pageerror',e=>errors.push(e.message))
  const widths=[390,1280]
  const data={bpe:[],sampling:[],attention:[],downloads:[],errors}
  const ready=n=>page.waitForFunction(order=>document.querySelector('#app')?.__vue_app__?.config.globalProperties.$frontmatter.order===order,n)
  for (const width of widths) {
    await page.setViewportSize({width,height:850})
    await page.goto(base+'05-text-language/tokenizers-and-bpe')
    await ready(502)
    const widget=page.locator('.byte-merge')
    const sample=widget.getByRole('combobox',{name:/^原文/})
    const rounds=widget.getByLabel('使用几轮合并')
    const options=await sample.locator('option').evaluateAll(items=>items.map(x=>x.value))
    if (options.length!==7) throw Error('Missing reader examples')
    for (const id of options) {
      await sample.selectOption(id)
      for (const round of [0,1,2]) {
        await rounds.selectOption(String(round))
        const steps=(await widget.locator('.trace code').allTextContents()).map(text=>JSON.parse(text))
        const status=await widget.getByRole('status').textContent()
        data.bpe.push({width,id,round,steps,status})
      }
    }
    if (await widget.evaluate(el=>el.scrollWidth>el.clientWidth+1)) throw Error('BPE widget overflow')
    if (width===390) {
      await sample.selectOption('test-01')
      await widget.screenshot({path:ARTIFACT_DIR+'/bpe-390.png'})
      const [download]=await Promise.all([page.waitForEvent('download'),page.locator('.vp-doc a[href$="/text-language.zip"]').first().click()])
      await download.saveAs(ARTIFACT_DIR+'/'+download.suggestedFilename())
      data.downloads.push(download.suggestedFilename())
    }
    await page.goto(base+'05-text-language/sampling')
    await ready(505)
    const sampling=page.locator('.sampling-lab')
    const draw=sampling.getByRole('slider')
    await draw.focus()
    await draw.press('Home')
    if (await draw.inputValue()!=='0') throw Error('Keyboard draw did not reset')
    for (const temperature of ['0.5','1','2']) {
      await sampling.getByLabel('温度').selectOption(temperature)
      for (const k of [0,1,2,3,4]) {
        await sampling.getByLabel('Top-k').selectOption(String(k))
        for (const p of ['1','0.9','0.75','0.6','0.5']) {
          await sampling.getByLabel('Top-p').selectOption(p)
          const probabilities=(await sampling.locator('.probability span:last-child').allTextContents()).map(parseFloat)
          const choices=await draw.evaluate(async input=>{
            const result=input.closest('section').querySelector('.sampling-result strong')
            const values=[]
            for (let i=0;i<100;i++) {
              input.value=String(i/100)
              input.dispatchEvent(new Event('input',{bubbles:true}))
              await Promise.resolve()
              values.push(result.textContent)
            }
            return values.join('')
          })
          data.sampling.push({width,temperature,k,p,probabilities,choices})
        }
      }
    }
    await sampling.getByRole('button',{name:'恢复四项原分布'}).press('Enter')
    if (await draw.inputValue()!=='0.62') throw Error('Draw reset failed')
    await page.goto(base+'06-transformer/causal-attention')
    await ready(602)
    const attention=page.locator('.attention-lab')
    for (const mode of ['causal','unmasked','leak']) {
      await attention.getByLabel('注意力计算方式').selectOption(mode)
      for (const changed of [false,true]) {
        await attention.getByRole('checkbox').setChecked(changed)
        for (const q of [0,1,2]) {
          await attention.getByLabel('观察查询行').selectOption(String(q))
          const result=JSON.parse(await attention.locator('.readout code').first().textContent())
          const rows=await attention.locator('tbody tr').evaluateAll(items=>items.map(tr=>Array.from(tr.cells).slice(1).map(c=>c.textContent.trim())))
          data.attention.push({width,mode,changed,q,result,rows})
        }
      }
    }
    if (width===1280) {
      const [download]=await Promise.all([page.waitForEvent('download'),page.locator('.vp-doc a[href$="/transformer-basics.zip"]').first().click()])
      await download.saveAs(ARTIFACT_DIR+'/'+download.suggestedFilename())
      data.downloads.push(download.suggestedFilename())
    }
  }
  if (errors.length) throw Error(JSON.stringify(errors))
  return data
}
