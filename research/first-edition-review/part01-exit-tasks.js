async page => {
  const root='http://127.0.0.1:4268/llm-from-zero/zh-cn/course/01-understanding-models/'
  const runs=[],errors=[]
  page.on('pageerror',err=>errors.push(err.message))
  page.on('console',msg=>{ if (msg.type()==='error'||/hydration.*mismatch/i.test(msg.text())) errors.push(msg.text()) })
  const need=(ok,name)=>{if(!ok)throw new Error(name)}
  const open=async slug=>{
    await page.goto(root+slug,{waitUntil:'networkidle'})
    await page.locator('main h1').first().waitFor()
  }
  const fold=async(text,expected)=>{
    const item=page.locator('main details').filter({hasText:text})
    need(await item.count()===1,'answer '+text)
    const b=item.locator('summary')
    if(await item.getAttribute('open')!==null)await b.click()
    await b.focus(); await b.press('Enter')
    need(await item.getAttribute('open')!==null,'open '+text)
    const body=await item.innerText()
    need(expected.every(x=>body.includes(x)),'answer content '+body)
    await b.press('Space')
    need(await item.getAttribute('open')===null,'close '+text)
  }
  for (const [width,theme] of [[320,'dark'],[1280,'light']]) {
    await page.setViewportSize({width,height:900})
    await page.emulateMedia({colorScheme:theme,reducedMotion:'reduce'})
    await open('model-parameters-training')
    const lab=page.locator('.parameter-lab')
    const train=lab.getByRole('button',{name:'训练一步',exact:true})
    for(let i=0;i<4;i++) await train.click()
    const metric=lab.locator('.metrics strong')
    const before=(await metric.allTextContents()).map(Number)
    need(before[0]===4 && before[1]===1.875,'four steps')
    await lab.getByRole('spinbutton').fill('5')
    need((await lab.locator('output').innerText()).includes('9.375'),'inference')
    need(JSON.stringify((await metric.allTextContents()).map(Number))===JSON.stringify(before),'unchanged training state')

    await open('text-and-next-token')
    const explorer=page.locator('.token-explorer')
    await explorer.locator('input[value=real]').check()
    const tokens=[]
    for(const [choice,wanted] of [['1',[12092,13,1533,2]],['3',[25521]],['4',[23120]]]){
      await explorer.locator('#token-sample').selectOption(choice)
      const ids=(await explorer.locator('li small').allTextContents()).map(x=>Number(x.match(/\d+$/)[0]))
      need(JSON.stringify(ids)===JSON.stringify(wanted),'token IDs')
      tokens.push(ids)
    }

    await open('from-base-to-assistant')
    await fold('若整理为任务输入与示范回答',['继续预训练','SFT'])
    await open('prompt-retrieval-finetuning')
    await fold('适配器来自先前训练',['离线训练','在线回答'])
    await open('model-and-product')
    const request=page.locator('.request-walkthrough'), logs=[]
    for(const [label,fragment] of [['可以读取本期手册','handbook-v2'],['只能查到旧手册','handbook-v1'],['可以读取，但没有相关内容','0 条匹配']]){
      await request.locator('select').selectOption({label})
      await request.getByRole('button',{name:/工具返回结果/}).click()
      const result=await request.locator('.trace').innerText()
      need(result.includes(fragment),'tool result')
      await request.getByRole('button',{name:/组织回答/}).click()
      logs.push({scenario:label,result,answer:await request.locator('.trace').innerText()})
    }
    need(logs[0].answer.includes('19:30') && logs[2].answer.includes('不足以确定'),'grounded response')
    await open('model-size-and-openness')
    await fold('约 7.45 GiB',['8 GB','权重'])
    await open('evidence-and-evaluation')
    await fold('训练分数相同没有决定新题表现',['50','20','乙是 0'])
    await open('choose-learning-route')
    const rates=page.locator('.compare-rates')
    for(let i=0;i<4;i++)await rates.getByRole('button',{name:'下一步'}).click()
    const finals=await rates.locator('.run').evaluateAll(runs=>runs.map(el=>Array.from(el.querySelectorAll('.values strong'),x=>Number(x.textContent))))
    for(const [rate,w,loss,pred] of finals){
      const target=2*(1-Math.pow(1-5*rate,4))
      need(Math.abs(w-target)<1e-8 && Math.abs(loss-2.5*(w-2)**2)<1e-5 && Math.abs(pred-3*w)<1e-8,'step table')
    }
    await fold('参考结果来自他人的已记录运行',['更新指定参数','外部资料','自己的实测'])
    await page.locator('main a').filter({hasText:'文件、路径与终端'}).last().click()
    await page.waitForURL('**/02-computer-python/files-paths-terminal')
    runs.push({width,theme,trained:before,inference:9.375,tokens,logs,finals,continued:page.url().split('/zh-cn/')[1]})
  }
  need(!errors.length,JSON.stringify(errors))
  return {runs,errors}
}
