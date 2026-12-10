// The installed helper passes the loopback secret on stdin. Only authored input is used.
const {chromium}=require(process.argv[2])
const fs=require('node:fs')
const assert=require('node:assert/strict')
const input=JSON.parse(fs.readFileSync(0,'utf8'))
const {width,origin}=input
const wide='🙂'
const mix='我学AI🙂e\u0301👩‍💻'
const size=s=>[...s].length
;(async()=>{
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try {
    const page=await browser.newPage({viewport:{width,height:900}})
    page.setDefaultTimeout(18000)
    const errors=[],cases=[],posts=[],layouts=[]
    page.on('pageerror',e=>errors.push(e.name))
    page.on('response',r=>{
      if(r.request().method()==='POST')posts.push([new URL(r.url()).pathname,r.status()])
    })
    await page.goto(origin)
    const body=page.locator('body')
    const see=async re=>assert.match(await body.ariaSnapshot(),re)
    const button=name=>page.getByRole('button',{name,exact:typeof name==='string'})
    const layout=async stage=>{
      const root=await page.evaluate(()=>document.documentElement.scrollWidth)
      assert.equal(root,width,stage+' root '+root)
      layouts.push([stage,root])
    }
    await see(/连接令牌/)
    await page.getByLabel('连接令牌').fill(input.key)
    await button('连接学习区 →').click()
    await button('学习任务').waitFor()
    await see(/新任务名称/)
    const write=async (field,text)=>{
      await field.fill('')
      await field.focus()
      await page.keyboard.insertText(text)
      assert.equal(await field.inputValue(),text)
    }
    async function boundary(field,submit,kind,max,good){
      assert.equal(size(good),max)
      const counter=page.locator('#'+await field.getAttribute('aria-describedby'))
      const checks=[]
      for(const sample of [mix,wide.repeat(max-1),wide.repeat(max),good+'文',wide.repeat(max+1),good]){
        const n=size(sample)
        await write(field,sample)
        const over=n>max
        assert.equal(await field.getAttribute('aria-invalid'),String(over))
        const label=await counter.textContent()
        assert.equal(label,over?'超出 1 个码点，请缩短后再提交':n+' / '+max+' 码点')
        if(over){
          assert.equal(await submit.isDisabled(),true)
          const sent=posts.length
          // Even a form submission that does not activate the button must hit the guard.
          await field.evaluate(el=>el.form.requestSubmit())
          await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve(true)))))
          assert.equal(sent,posts.length)
          assert.equal(await field.inputValue(),sample)
          await layout(kind+' overflow')
          if(kind==='annotation'&&sample===good+'文'){
            await page.locator('.save-section').screenshot({path:input.shot,animations:'disabled'})
          }
        }
        checks.push([n,sample.length,over])
      }
      cases.push({kind,max,checks})
    }
    const title='单'.repeat(159)+wide
    const task=page.getByLabel('新任务名称')
    await boundary(task,button('创建任务'),'task',160,title)
    await write(task,' '+title+' ')
    assert.equal(await page.locator('#task-count').textContent(),'160 / 160 码点')
    await button('创建任务').press('Enter')
    const question=page.getByLabel('这次想弄清什么？')
    await question.waitFor()
    assert.equal(await page.locator('.page-title h1').textContent(),title)
    await layout('task')
    const query='保存回执丢失'+wide.repeat(1018)
    await boundary(question,button(/提交问题/),'question',1024,query)
    await button(/提交问题/).press('Enter')
    const note=page.getByLabel('笔记标题')
    await note.waitFor()
    await see(/我的注释/)
    const save=button('保存笔记')
    const noteTitle='A'.repeat(158)+'e\u0301'
    const annotation='注'.repeat(1997)+'👩‍💻'
    await boundary(note,save,'note-title',160,noteTitle)
    await boundary(page.getByLabel('我的注释'),save,'annotation',2000,annotation)
    await save.press('Enter')
    await page.locator('.receipt').waitFor()
    await button(/打开已保存笔记/).click()
    await page.locator('.saved-note').waitFor()
    assert.equal(await page.locator('.page-title h1').textContent(),noteTitle)
    assert.equal(await page.locator('.annotation p').textContent(),annotation)
    await layout('saved note')
    await button('修改这份笔记').click()
    await note.waitFor()
    assert.equal(await note.inputValue(),noteTitle)
    assert.equal(await page.getByLabel('我的注释').inputValue(),annotation)
    const review=button('记录人工审核')
    for(const [taskName,field,kind] of [['有主张练习','理由','reason'],['空主张练习','没有主张时的审核说明','no-claims']]){
      await button(new RegExp(taskName)).click()
      await page.getByRole('heading',{name:taskName,exact:true}).waitFor()
      await page.locator('.history li button').waitFor({state:'attached'})
      const history=page.locator('.history')
      if(!await history.evaluate(el=>el.open))await history.locator('summary').click()
      await history.locator('li button').click()
      await page.locator('.review-section summary').click()
      await see(/记录人工审核/)
      await boundary(page.getByLabel(field,{exact:true}),review,kind,2000,wide.repeat(2000))
      await Promise.all([page.waitForResponse(r=>r.url()===origin+'/api/reviews'&&r.status()===200),review.press('Enter')])
      await page.getByText(/人工审核已记录/).waitFor()
      await layout(kind)
    }
    assert.deepEqual(errors,[])
    assert.deepEqual(posts,[['/api/tasks',201],['/api/asks',202],['/api/notes',200],['/api/reviews',200],['/api/reviews',200]])
    console.log(JSON.stringify({width,version:browser.version(),cases,posts,layouts,errors}))
  } finally {await browser.close()}
})().catch(e=>{console.error(e.message.replaceAll(input.key,'[redacted]').slice(0,800));process.exitCode=1})
