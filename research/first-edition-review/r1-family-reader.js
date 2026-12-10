async page => {
  const root = 'http://127.0.0.1:4270/llm-from-zero/zh-cn/'
  const model = 'models/deepseek-r1', paper = 'papers/deepseek-r1'
  const main = page.locator('main .vp-doc')
  const need = (yes, message) => { if (!yes) throw Error(message) }
  const widths = [], errors = []
  page.on('pageerror', e => errors.push(e.message))
  page.on('console', m => { if (/hydration.*mismatch/i.test(m.text())) errors.push(m.text()) })
  async function search(phrase, slug, anchor) {
    await page.goto(root)
    await page.getByRole('button',{name:'搜索教程'}).click()
    const box = page.locator('.VPLocalSearchBox')
    await box.locator('input[type=search]').fill(phrase)
    await box.locator('a.result').filter({hasText:phrase}).first().click()
    await page.waitForURL(root+slug+'#'+anchor)
    await main.locator('#'+anchor).waitFor()
  }
  async function layout(width) {
    const seen = []
    for (const size of [16,19,22]) {
      const values = await page.evaluate(s => {
        document.documentElement.style.setProperty('--ev-doc-font-size',s+'px')
        return [document.documentElement.scrollWidth,getComputedStyle(document.querySelector('main .vp-doc p')).fontSize]
      },size)
      need(values[0] === width && values[1] === size+'px','layout '+JSON.stringify(values))
      seen.push(values)
    }
    await page.evaluate(() => document.documentElement.style.removeProperty('--ev-doc-font-size'))
    return seen
  }
  for (const width of [320,390,1280]) {
    await page.setViewportSize({width,height:900})
    await page.emulateMedia({reducedMotion:'reduce',colorScheme:width===320?'dark':'light'})
    await search('能直接交换 token 编号吗',model,'tokenizer-identity')
    const tokens=await main.locator('#tokenizer-identity').locator('xpath=following::table[1]').innerText()
    need(tokens.includes('1555、1793、1729') && tokens.includes('99360、90286、53222'),'token rows')
    const modelSizes=await layout(width)
    await page.getByRole('button',{name:'收藏本篇',exact:true}).click()
    await page.getByRole('button',{name:'已收藏',exact:true}).waitFor()
    const para=main.locator('p').filter({hasText:'safetensors 权重文件开头'}).first()
    await para.evaluate(el=>{
      const b=el.getBoundingClientRect()
      window.scrollBy({top:b.top+b.height*.25-128,behavior:'instant'})
    })
    const path=new URL(root+model).pathname
    await page.waitForFunction(p=>{
      const record=JSON.parse(localStorage.getItem('llm0-reading-bookmark:'+p)||'null')
      return record?.position?.heading==='one-extra-matrix' && record.scrollY>0
    },path)
    const before=await para.boundingBox()
    await page.goto(root+'reading',{waitUntil:'networkidle'})
    const library=page.locator('.reading-library')
    const saved=library.locator('.saved-item').filter({hasText:'小模型从谁那里学到了什么'})
    await saved.waitFor()
    await library.locator('ol a').filter({hasText:'小模型从谁那里学到了什么'}).click()
    await page.waitForURL(root+model)
    await page.waitForFunction(y=>{
      const el=[...document.querySelectorAll('main p')].find(p=>p.textContent.includes('safetensors 权重文件开头'))
      return el && Math.abs(el.getBoundingClientRect().top-y)<12
    },before.y)
    const after=await para.boundingBox()
    await page.getByRole('button',{name:'已收藏',exact:true}).click()
    await page.getByRole('button',{name:'收藏本篇',exact:true}).waitFor()
    await main.getByRole('link',{name:'原始论文两张表的带读'}).click()
    await page.waitForURL(root+paper+'#two-32b-rows')
    await main.locator('#two-32b-rows').waitFor()
    const paperSizes=await layout(width)
    await search('分别在哪张表',paper,'which-baseline')
    need((await main.innerText()).includes('QwQ-32B-Preview'),'baseline')
    await page.goto(root+'course/11-reinforcement/reasoning-model-pipeline')
    await main.getByRole('link',{name:'两份 1.5B 的参数差额'}).click()
    await page.waitForURL(root+model+'#one-extra-matrix')
    await main.locator('#one-extra-matrix').waitFor()
    widths.push({width,modelSizes,paperSizes,restored:[before.y,after.y]})
  }
  need(!errors.length,JSON.stringify(errors))
  return {widths,errors}
}
