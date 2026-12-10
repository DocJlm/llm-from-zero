// Read the temporary loopback capability only from stdin.
const {chromium}=require(process.argv[2])
const assert=require('node:assert/strict')
const input=JSON.parse(require('node:fs').readFileSync(0,'utf8'))
;(async()=>{
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    const page=await browser.newPage({viewport:{width:320,height:920}})
    page.setDefaultTimeout(15000)
    const posts=[],errors=[],counts=[],saved=[]
    page.on('pageerror',e=>errors.push(e.name))
    page.on('response',r=>{
      if(r.request().method()==='POST')posts.push([new URL(r.url()).pathname,r.status()])
    })
    await page.goto(input.origin)
    const button=name=>page.getByRole('button',{name,exact:typeof name==='string'})
    await page.getByLabel('连接令牌').fill(input.key)
    await button('连接学习区 →').click()
    const task=page.getByLabel('新任务名称')
    await task.fill('标题练习')
    await button('创建任务').click()
    await page.getByLabel('这次想弄清什么？').fill('保存回执丢失后怎么办？')
    await button(/提交问题/).click()
    const title=page.getByLabel('笔记标题')
    const submit=button('保存笔记')
    async function put(s){
      await title.fill('')
      await title.focus()
      await page.keyboard.insertText(s)
      await check(s)
    }
    async function check(s){
      assert.equal(await title.inputValue(),s)
      const n=[...s].length
      const label=await page.locator('#'+await title.getAttribute('aria-describedby')).textContent()
      assert.equal(label,n>160?'超出 1 个码点，请缩短后再提交':n+' / 160 码点')
      assert.equal(await submit.isDisabled(),n>160)
      counts.push([n,s.length,n>160])
    }
    async function commit(s,edit=true){
      await submit.click()
      await page.locator('.receipt').waitFor()
      const revision=saved.length+1
      assert.match(await page.locator('.receipt strong').innerText(),new RegExp('修订 '+revision+'$'))
      await button(/打开已保存笔记/).click()
      await page.locator('.saved-note').waitFor()
      assert.equal(await page.locator('.page-title h1').textContent(),s)
      assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),320)
      saved.push(revision)
      if(edit){
        await button('修改这份笔记').click()
        await title.waitFor()
        assert.equal(await title.inputValue(),s)
      }
    }
    const base='学'.repeat(159)
    const full=base+'🙂'
    await put('第一次保存')
    await commit('第一次保存')
    await put('我学AI🙂')
    await put(full)
    await page.keyboard.insertText('甲')
    await check(full+'甲')
    await title.press('Backspace')
    await check(full)
    await commit(full)
    await put(base+'e\u0301')
    await put(base+'\u00e9')
    await commit(base+'\u00e9',false)
    assert.deepEqual(errors,[])
    assert.deepEqual(posts,[['/api/tasks',201],['/api/asks',202],...saved.map(()=>['/api/notes',200])])
    console.log(JSON.stringify({width:320,version:browser.version(),saved,counts,posts,errors}))
  }finally{await browser.close()}
})().catch(e=>{console.error(e.message.replaceAll(input.key,'[redacted]').slice(0,800));process.exitCode=1})
