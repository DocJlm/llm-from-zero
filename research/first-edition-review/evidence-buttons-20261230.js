async page=>{
  const {files,answer,folder}=__CONFIG__
  const origin='http://127.0.0.1:42819'
  const cases=[]
  const check=(v,t)=>{if(!v)throw Error(JSON.stringify(t))}
  for(const width of [320,1280])for(const code of ['note_unavailable','unauthorized']){
    const ctx=await page.context().browser().newContext({viewport:{width,height:880},
      hasTouch:width===320,locale:'zh-CN',reducedMotion:'reduce'})
    const calls=[],errors=[]
    let resume,arrive
    const hold=new Promise(r=>resume=r)
    const received=new Promise(r=>arrive=r)
    try{
      const p=await ctx.newPage()
      p.setDefaultTimeout(7000)
      p.on('pageerror',e=>errors.push(e.message.slice(0,150)))
      await ctx.route('**/*',async route=>{
        const req=route.request()
        if(!req.url().startsWith(origin+'/')){
          errors.push('unexpected host')
          return route.abort()
        }
        const path=req.url().slice(origin.length).split('?')[0]
        const asset=files[path]
        if(asset)return route.fulfill({path:asset})
        const send=(json,status=200)=>route.fulfill({json,status})
        calls.push([req.method(),path])
        if(path==='/api/library')return send({
          state:{revision:1,allowed_assets:[],current_heads:{}},
          tasks:[{task_id:'task1',title:'核对一次保存'}],
          bundles:[{bundle_id:'b1',title:'手工输入',views:[],sources:[]}],
          attempts:[{task_id:'task1',attempt_id:'a1',visibility:'current',question:'分母是哪一个？'}],
          notes:[],asrs:[],jobs:[],backends:{},more:{},allow_review:true,allow_note_write:true})
        if(path==='/api/attempt')return send({
          attempt:{bundle_id:'b1',attempt_id:'a1'},packet:{model_input:{question:'分母是哪一个？'},dropped:[],bindings:[]},
          visibility:'current',state:'candidate_passed',candidate:{origin:'operator',check:{mechanical_status:'passed'}},
          candidate_body_base64:answer})
        if(path==='/api/save'){
          const data=req.postDataJSON()
          check(data.attempt_id==='a1'&&data.title==='留住原回执'&&data.expected_note_revision===0,'save input')
          return send({outcome:'committed',result:{revision:1,note_id:data.note_id}})
        }
        if(path==='/api/note-history')return send({revisions:[]})
        if(path==='/api/note'){
          arrive(true)
          await hold
          return send({error_code:code,message:code==='unauthorized'?'本次连接失效':'这次读取未完成'},code==='unauthorized'?401:503)
        }
        errors.push(path)
        return route.abort()
      })
      const click=async el=>{
        await el.evaluate(e=>e.scrollIntoView({behavior:'instant',block:'center'}))
        if(width===320)await el.tap()
        else await el.press('Enter')
      }
      const button=name=>p.getByRole('button',{name,exact:true})
      await p.goto(origin+'/',{waitUntil:'load'})
      await p.locator('.connect-form input').fill('local-display-only')
      await click(button('连接工作库'))
      await click(button('核对一次保存'))
      await click(button('分母是哪一个？'))
      await p.locator('.save-section input').fill('留住原回执')
      await click(button('保存学习笔记'))
      const controls=p.locator('.saved-confirmation button')
      const state=()=>controls.evaluateAll(els=>els.map(el=>[el.textContent,el.disabled,getComputedStyle(el).opacity]))
      const first=button('重新打开这份笔记')
      await first.waitFor()
      await p.waitForFunction(()=>document.querySelector('.saved-confirmation button:enabled'))
      const before=await state()
      await click(first)
      check(await Promise.race([received,new Promise(r=>setTimeout(()=>r(false),5000))]),'read missing')
      const pending=await state()
      const shot=width+'-'+code
      await p.locator('.saved-confirmation').screenshot({path:folder+'/'+shot+'-pending.png',animations:'disabled'})
      resume()
      const message=code==='unauthorized'?'本次连接失效':'这次读取未完成'
      await p.getByText(message,{exact:true}).waitFor()
      const after=await state()
      const reconnect=await p.locator('.connect-form').isVisible()
      const stillSaved=await p.locator('.saved-confirmation').isVisible()
      const overflow=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
      check(before.length===2&&before.every(b=>!b[1]),before)
      check(pending.length===2&&pending.every(b=>b[1]&&Number(b[2])<1),pending)
      check(calls.filter(([m])=>m==='POST').length===1&&calls.filter(([,u])=>u==='/api/save').length===1,calls)
      check(calls.filter(([,u])=>u==='/api/note-history').length===1,calls)
      if(code==='unauthorized'){
        check(after.length===0&&reconnect&&!stillSaved,'disconnect')
        check(await p.locator('.connect-form input').inputValue()==='','form')
      }else{
        check(JSON.stringify(after)===JSON.stringify(before)&&!reconnect&&stillSaved,'recover')
        check((await p.locator('.saved-confirmation strong').innerText()).includes('修订 1'),'receipt')
      }
      await p.locator(reconnect?'.connect-form':'.saved-confirmation').screenshot({path:folder+'/'+shot+'-after.png',animations:'disabled'})
      check(!errors.length&&overflow<=1,[errors,overflow])
      cases.push({width,code,requests:calls,before,pending,after,stillSaved,reconnect,overflow})
    }finally{resume();await ctx.close()}
  }
  return {cases}
}
