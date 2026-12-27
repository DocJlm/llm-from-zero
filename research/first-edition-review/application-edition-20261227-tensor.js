async page => {
  const {base,folder,reference} = __CONFIG__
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
      const info={width,font,touch,visits:[]}
      const root=base+'zh-cn/'
      const guide=root+'resources/'
      const checkZip=guide+'#check-lab-zip'
      const counts=guide+'#count-files'
      const copy=root+'labs/capability-project#missing-marker'
      const ten=root+'labs/unified-multimodal#ten-validation-steps'
      info.states=[]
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
      const open=async url=>{
        await p.goto(url)
        await measure(url)
      }
      await p.goto(guide)
      const prefs=p.getByRole('button',{name:'阅读设置',exact:true})
      await prefs.waitFor()
      if(font===22){
        await prefs.click()
        await p.getByRole('slider',{name:/字号/}).press('End')
        await prefs.click()
      }

      await open(checkZip)
      const board=p.getByRole('region',{name:'核对下载文件'})
      await board.waitFor()
      const choose=async name=>press(board.getByRole('button',{name,exact:true}))
      const shot=async name=>{
        const file=name+'-'+width+'.png'
        const height=Math.max(940,Math.ceil((await board.boundingBox()).height)+200)
        if(height!==940)await p.setViewportSize({width,height})
        await p.waitForTimeout(300)
        await board.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
        await p.waitForTimeout(420)
        const hidden=await board.evaluate(el=>Array.from(el.querySelectorAll('button')).some(b=>{
          const r=b.getBoundingClientRect()
          return !b.contains(document.elementFromPoint(r.left+r.width/2,r.top+r.height/2))
        }))
        check(!hidden,[width,'button behind another element'])
        await board.screenshot({path:folder+'/'+file,animations:'disabled'})
        pictures.push({width,file,height})
        if(height!==940){await p.setViewportSize({width,height:940});await p.waitForTimeout(360)}
      }
      const box=board.locator('.file-counts')
      const verify=async (label,expected)=>{
        await p.waitForTimeout(270)
        const value=await board.evaluate(el=>({
          spill:el.scrollWidth-el.clientWidth,
          section:el.querySelector('.file-counts')?.innerText || '',
          status:el.querySelector('.verdict')?.innerText,
          viewport:document.documentElement.scrollWidth-innerWidth
        }))
        check(value.spill<=1&&value.viewport<=1,[width,label,value])
        if(expected.length)check(expected.every(s=>value.section.includes(s)),[label,value])
        else check(!value.section,[label,value])
        info.states.push({label,status:value.status,spill:value.spill,viewport:value.viewport})
      }
      await choose('检查点包')
      await verify('example',['2890','10 个训练检查点','288 份验证输出'])
      check((await board.innerText()).includes('未读取你的文件'),width)
      await shot('selection')
      await choose('表格图')
      await verify('web media',[])
      await choose('粘贴摘要')
      const field=board.locator('#zip-sha')
      const enter=async (label,code,words)=>{
        await field.fill(code)
        check(!await box.count(),label)
        await field.press('Enter')
        await verify(label,words)
      }
      await enter('current',reference[0].toUpperCase(),['2890','训练检查点'])
      await enter('capability',reference[1],['31 处','.safetensors','29 份','unmarked.pt'])
      await shot('marker')
      await enter('older',reference[5],[])
      check(info.states.at(-1).status.includes('原包'),info.states.at(-1))
      await enter('workbook',reference[2],['88 处','85 份','n35-response.bin','1 处在内层'])
      await enter('nested',reference[3],['3 处','2 处在内层','剩 1 份'])
      await enter('outside',reference[4],[])
      await enter('unknown','0'.repeat(64),[])
      await choose('清空')
      await p.waitForTimeout(150)
      check(!await box.count()&&!await board.locator('.verdict').count()&&!await field.inputValue(),width)
      info.reset=true
      await choose('选择文件')
      await choose('检查点包')
      await follow('为什么文件数和模型数不同？',counts)
      await follow('拿第 3 步的两份存档做对照',copy)
      await follow('回到下载包查询',counts)
      await follow('十次验证的目录',ten)
      await follow('下载包查询',checkZip)
      visits.push(info)
    }finally{await ctx.close()}
  }
  return {visits,errors,pictures}
}
