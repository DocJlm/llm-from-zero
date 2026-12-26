async page => {
  const {base,folder,items,altered,renamed,checks} = __CONFIG__
  const visits=[],errors=[],pictures=[]
  const check=(ok,note)=>{ if(!ok)throw Error(JSON.stringify(note)) }
  for(const [width,font] of [[320,22],[390,17],[768,22],[1280,17]]){
    const touch=width<500
    const ctx=await page.context().browser().newContext({
      viewport:{width,height:940},colorScheme:font===22?'dark':'light',
      hasTouch:touch,reducedMotion:'reduce'
    })
    try{
      const p=await ctx.newPage()
      p.setDefaultTimeout(34000)
      p.on('pageerror',e=>errors.push(e.message.slice(0,130)))
      p.on('console',m=>{
        if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text().slice(0,160))
      })
      p.on('response',r=>{if(r.status()>=400)errors.push([r.status(),r.url().split('?')[0].slice(-96)])})
      const info={width,font,touch,visits:[],states:[],sent:[]}
      let checking=false
      p.on('request',r=>{if(checking&&(!['GET','HEAD'].includes(r.method())||r.resourceType()==='fetch'||r.resourceType()==='xhr'))info.sent.push([r.method(),r.resourceType()])})
      const guide=base+'zh-cn/resources/'
      const part=base+'zh-cn/course/13-inference-deployment/'
      const lab=base+'zh-cn/labs/reservation-translation#shared-questions'
      const card=p.getByRole('region',{name:'核对下载文件'})
      const input=card.locator('input[type=file]')
      const details=card.locator('details')
      const more=details.locator('summary')
      const match=card.locator('.identity')
      const main=p.locator('main .vp-doc')
      const measure=async url=>{
        await p.waitForURL(url)
        const heading=main.locator('#'+url.split('#')[1])
        await heading.waitFor()
        await p.waitForFunction(n=>getComputedStyle(document.querySelector('main .vp-doc p')).fontSize===n+'px',font)
        await p.evaluate(()=>document.fonts.ready.then(()=>true))
        await p.waitForTimeout(700)
        const m=await heading.evaluate(el=>({
          id:el.id,top:Math.round(el.getBoundingClientRect().top),
          spill:document.documentElement.scrollWidth-innerWidth,
          math:document.querySelectorAll('main .katex-error').length
        }))
        check(m.top>=0&&m.top<670&&m.spill<=1&&!m.math,[width,m])
        info.visits.push(m)
      }
      const press=async el=>touch?await el.tap():await el.press('Enter')
      const follow=async (name,url)=>{
        const link=main.getByRole('link',{name,exact:true})
        await link.waitFor()
        check(await link.evaluate(el=>el.href)===url,[name,url])
        await press(link)
        await measure(url)
      }
      const shot=async key=>{
        const file=key+'-'+width+'.png'
        await p.screenshot({path:folder+'/'+file,animations:'disabled'})
        pictures.push({file,width})
      }
      await p.goto(guide+'#check-lab-zip')
      await card.waitFor()
      const prefs=p.getByRole('button',{name:'阅读设置',exact:true})
      if(font===22){
        await prefs.click()
        await p.getByRole('slider',{name:/字号/}).press('End')
        await prefs.click()
      }
      await p.waitForFunction(n=>getComputedStyle(document.querySelector('main .vp-doc p')).fontSize===n+'px',font)
      await p.evaluate(()=>document.fonts.ready.then(()=>true))
      await p.waitForTimeout(1100)
      const checkScope=async (kind,word,hash)=>{
        await card.locator('.identity.'+kind).waitFor()
        check((await card.locator('.digest').first().innerText()).includes(hash),'digest '+kind)
        const compare=['original','unknown','retired'].includes(kind)
        check((await more.innerText()).includes(compare?'查看现用包的说明':'查来源与许可位置'),kind)
        if(!(await details.evaluate(el=>el.open)))await press(more)
        await details.locator('.note').first().waitFor()
        const text=await details.innerText()
        check(text.includes(word)&&text.includes('不能据此确定')===compare,[kind,word,text])
        check(await details.locator('a[href="#pack-contents"]').count()===(kind==='current'?1:0),kind)
        const spill=await card.evaluate(el=>Math.max(document.documentElement.scrollWidth-innerWidth,
          ...[el,...el.querySelectorAll('.note,.digest,.filename,.identity,summary')].map(x=>x.scrollWidth-x.clientWidth)))
        check(spill<=1,[width,word,spill])
        info.states.push([kind,hash.slice(0,12),spill])
      }
      const snap=async key=>{
        await details.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
        await p.waitForTimeout(330)
        await shot(key)
      }
      checking=true
      await input.setInputFiles(altered.file)
      await checkScope('unknown','文件的内容和使用范围',altered.hash)
      await snap('unknown')
      await input.setInputFiles(renamed)
      await checkScope('current','7 条手写回答',items.at(-1).hash)
      check((await match.innerText()).includes('所选文件名与记录不同'),'renamed')
      await press(card.getByRole('button',{name:'粘贴摘要',exact:true}))
      for (const row of [...checks,...items]){
        await card.getByRole('textbox').fill(row.hash)
        await press(card.getByRole('button',{name:'核对摘要',exact:true}))
        await checkScope(row.kind,row.word,row.hash)
      }
      checking=false
      await snap('source')
      await follow('哪些包带权重，哪些包能重算评分？',guide+'#pack-contents')
      await follow('前 8 题与评分包重合',lab)
      check(await main.locator('pre').filter({hasText:'small = lines('}).count()===1,'comparison')
      await follow('查看三个包各自带了什么',guide+'#pack-contents')
      await follow('核对采集时的客户端',part+'benchmark#record-client-version')
      await follow('客户端怎样认定一次传输结束',part+'model-service#stream-ending')
      await follow('亲手对比两个版本',part+'benchmark#record-client-version')
      visits.push(info)
    }finally{await ctx.close()}
  }
  return {visits,errors,pictures}
}
