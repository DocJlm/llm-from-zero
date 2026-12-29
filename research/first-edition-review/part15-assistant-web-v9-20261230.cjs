// Installed assistant only. The temporary service URL and capability arrive over stdin.
const {chromium}=require(process.argv[2])
const input=JSON.parse(require('node:fs').readFileSync(0,'utf8'))
const title='恢复前先查回执'
const annotation='确认同一个操作，不要再保存一份。'
const question='一次笔记已经提交，但页面没有收到保存确认，该先检查什么？'
const must=(ok,why)=>{if(!ok)throw Error(why)}
let stage='open'
;(async()=>{
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try {
    const page=await browser.newPage({viewport:{width:input.width,height:870},hasTouch:input.width===320,locale:'zh-CN',reducedMotion:'reduce'})
    page.setDefaultTimeout(10000)
    const errors=[]
    page.on('pageerror',err=>errors.push(err.name))
    const btn=(name)=>page.getByRole('button',{name,exact:typeof name==='string'})
    async function press(el) {
      await el.scrollIntoViewIfNeeded()
      await el.click({trial:true})
      if(input.width===320)await el.tap()
      else {
        await el.focus()
        must(await el.evaluate(e=>e===document.activeElement),'focus')
        await el.press('Enter')
      }
    }
    const widths=[]
    async function fit(){
      const delta=await page.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
      must(delta<=1,'overflow '+delta)
      widths.push(delta)
    }
    const data={phase:input.phase,width:input.width,widths}
    await page.goto(input.origin)
    if(input.previous){
      await page.getByLabel('连接令牌').fill(input.previous)
      const pending=page.waitForResponse(r=>new URL(r.url()).pathname==='/api/status')
      await press(btn('连接学习区 →'))
      must((await pending).status()===401,'old session status')
      must(await page.getByLabel('连接令牌').isVisible()&&!await btn('学习任务').count(),'old session')
      data.previousDenied=true
    }
    stage='login'
    await page.getByLabel('连接令牌').fill(input.capability)
    await press(btn('连接学习区 →'))
    await btn('学习任务').waitFor()
    await fit()
    if(input.phase==='write'){
      stage='choose'
      await press(btn(/交付章节阅读/))
      await page.getByLabel('这次想弄清什么？').fill(question)
      stage='ask'
      await press(btn(/提交问题/))
      await page.getByRole('heading',{name:'选入的完整原文'}).waitFor({timeout:20000})
      await page.locator('.claim-text').first().waitFor({timeout:20000})
      const quotes=await page.locator('.claim-text').allTextContents()
      must(quotes.length>0,'no excerpt')
      data.paragraphs=quotes.length
      stage='source'
      await press(page.locator('.source-link').first())
      if(!await page.locator('.evidence-card details[open]').count())await press(page.locator('summary').filter({hasText:'核对来源位置'}).first())
      must(await page.locator('.evidence-card details[open]').count()>0,'no location')
      await fit()
      const heading=page.locator('#note-title')
      await heading.fill('我学AI🙂')
      await page.getByText('5 / 160 码点',{exact:true}).waitFor()
      const edge='学'.repeat(159)+'🙂'
      await heading.fill(edge)
      await page.getByText('160 / 160 码点',{exact:true}).waitFor()
      must((await heading.inputValue())===edge&&await btn('保存笔记').isEnabled(),'160')
      await heading.fill(edge+'学')
      must((await heading.inputValue())===edge+'学'&&await btn('保存笔记').isDisabled(),'161')
      data.limits=[5,160,161]
      await heading.fill(title)
      await page.locator('#annotation').fill(annotation)
      await fit()
      stage='commit'
      let posts=0
      page.on('request',r=>{
        if(new URL(r.url()).pathname==='/api/notes'&&r.method()==='POST')posts++
      })
      await press(btn('保存笔记'))
      const receipt=page.locator('.receipt')
      await receipt.getByText('已提交 · 修订 1').waitFor()
      data.note=await receipt.locator('code').innerText()
      data.operation=await page.locator('.operation-note code').innerText()
      await fit()
      await press(receipt.getByRole('button',{name:/打开已保存笔记/}))
      await page.getByRole('heading',{name:title}).waitFor()
      await page.getByText(annotation,{exact:true}).waitFor()
      data.sources=await page.locator('.saved-note blockquote').count()
      must(posts===1&&data.sources>0,'receipt')
      data.writes=posts
      stage='edit'
      await press(btn('修改这份笔记'))
      await heading.waitFor()
      must(await heading.inputValue()===title&&await page.locator('#annotation').inputValue()===annotation,'edit initial')
      await heading.fill('尚未保存的试写')
      await press(btn('学习任务'))
      await press(btn(/另一份阅读/))
      must(!await page.locator('#note-title').isVisible()&&!(await page.getByLabel('这次想弄清什么？').inputValue()),'task reset')
      data.switched=true
    }else{
      stage='read saved'
      await press(btn('笔记'))
      if(input.phase==='reopen'){
        await press(btn(new RegExp(title)))
        await page.getByRole('heading',{name:title}).waitFor()
        await page.getByText(annotation,{exact:true}).waitFor()
        data.sources=await page.locator('.saved-note blockquote').count()
        must(data.sources>0,'sources')
      }else{
        await press(btn(/当前内容已隐藏/))
        await page.getByText('当前资料范围不再允许显示这份笔记。',{exact:true}).waitFor()
        const body=await page.locator('body').innerText()
        must(!body.includes(title)&&!body.includes(annotation)&&!await page.locator('.saved-note blockquote').count(),'redaction')
        data.redacted=true
      }
    }
    await fit()
    must(!errors.length,'runtime')
    data.errors=errors
    await press(btn('断开页面连接'))
    await page.getByLabel('连接令牌').waitFor()
    must((await page.getByLabel('连接令牌').inputValue())==='','disconnect')
    data.disconnected=true
    process.stdout.write(JSON.stringify(data))
  }finally{await browser.close()}
})().catch(e=>{
  let msg=String(e.message)
  for(const key of [input.capability,input.previous])if(key)msg=msg.replaceAll(key,'[removed]')
  console.error(stage,msg.slice(0,390))
  process.exitCode=1
})
