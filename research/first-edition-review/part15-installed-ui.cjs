// Run with the Playwright package path; the short-lived connection secret arrives on stdin.
const { chromium } = require(process.argv[2])
const fs = require('node:fs')
const input = JSON.parse(fs.readFileSync(0, 'utf8'))
const question = '保存提示丢失以后，为什么要先查询操作回执？'
const title = '核对学习笔记的保存回执'
const annotation = '本地摘录后，按原操作编号确认。'

;(async () => {
  const browser = await chromium.launch({channel:'chrome',headless:true})
  try {
    const page = await browser.newPage({viewport:{width:input.width,height:850}})
    page.setDefaultTimeout(20000)
    async function activate(button) {
      await button.click({trial:true})
      await button.press('Enter')
    }
    const errors = []
    page.on('pageerror', error => errors.push(error.name))
    await page.goto(input.origin)
    await page.getByLabel('连接令牌').fill(input.capability)
    await activate(page.getByRole('button',{name:'连接学习区 →'}))
    await page.getByRole('button',{name:'学习任务',exact:true}).waitFor()
    let result = {}
    if (input.phase === 'write') {
      await activate(page.getByRole('button',{name:/安装版阅读核对/}))
      await page.getByLabel('这次想弄清什么？').fill(question)
      await activate(page.getByRole('button',{name:/提交问题/}))
      await page.getByRole('heading',{name:'选入的完整原文'}).waitFor()
      const quotes=await page.locator('.claim-text').allTextContents()
      await page.getByLabel('笔记标题').fill(title)
      await page.getByLabel('我的注释').fill(annotation)
      await activate(page.getByRole('button',{name:'保存笔记',exact:true}))
      const receipt=page.locator('.receipt')
      await receipt.getByText('已提交 · 修订 1').waitFor()
      const noteId=await receipt.locator('code').innerText()
      await activate(receipt.getByRole('button',{name:/打开已保存笔记/}))
      await page.getByRole('heading',{name:title}).waitFor()
      await page.getByText(annotation,{exact:true}).waitFor()
      const sources=await page.locator('.saved-note blockquote').allTextContents()
      if (!sources.length) throw Error('No saved source quotes')
      result={noteId,sources,answerParagraphs:quotes.length}
    } else {
      await Promise.all([
        page.waitForResponse(r=>new URL(r.url()).pathname==='/api/notes' && r.request().method()==='GET'),
        activate(page.getByRole('button',{name:'笔记',exact:true}))
      ])
      const visible = input.phase === 'reopen'
      const noteButton=page.getByRole('button',{name:visible?new RegExp(title):/当前内容已隐藏/})
      await activate(noteButton)
      if (visible) {
        await page.getByRole('heading',{name:title}).waitFor()
        await page.getByText(annotation,{exact:true}).waitFor()
        result={sources:await page.locator('.saved-note blockquote').allTextContents()}
      } else {
        try {
          await page.getByText('当前资料范围不再允许显示这份笔记。',{exact:true}).waitFor()
        } catch (error) {
          throw Error(error.message+' '+(await page.locator('body').innerText()).slice(-850))
        }
        const body=await page.locator('body').innerText()
        if (body.includes(title)||body.includes(annotation)||await page.locator('.saved-note blockquote').count()) throw Error('Redaction failed')
        result={redacted:true}
      }
    }
    const overflow=await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1)
    if (errors.length || overflow) throw Error('Layout or runtime error')
    await page.screenshot({path:input.screenshot})
    console.log(JSON.stringify({phase:input.phase,width:input.width,errors,overflow,...result}))
  } finally {
    await browser.close()
  }
})().catch(error=>{console.error(error.message.replaceAll(input.capability,'[redacted]'));process.exitCode=1})
