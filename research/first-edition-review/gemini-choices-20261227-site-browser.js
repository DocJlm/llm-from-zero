async page => {
  const {base,folder} = __CONFIG__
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
      const guide=root+'models/gemini'
      const lab=root+'labs/gemini#graph-score-check'
      const layers=guide+'#graphwalks-f1'
      const live=guide+'#gemini-live-tasks'
      const who=root+'course/16-multimodal/speech-recognition#speaker-evidence'
      const stop=root+'course/16-multimodal/speech-generation-dialogue#cancel-speech'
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

      await open(layers)
      const board=main.locator('[data-graph-layers]')
      await board.waitFor()
      const choose=async name=>press(board.getByRole('button',{name,exact:true}))
      const shot=async name=>{
        const file=name+'-'+width+'.png'
        const height=Math.max(940,Math.ceil((await board.boundingBox()).height)+200)
        if(height!==940)await p.setViewportSize({width,height})
        await p.waitForTimeout(300)
        await board.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
        await p.waitForTimeout(420)
        const hidden=await board.evaluate(el=>Array.from(el.querySelectorAll('button, input')).some(b=>{
          const r=b.getBoundingClientRect()
          return !b.contains(document.elementFromPoint(r.left+r.width/2,r.top+r.height/2))
        }))
        check(!hidden,[width,'button behind another element'])
        await board.screenshot({path:folder+'/'+file,animations:'disabled'})
        pictures.push({width,file,height})
        if(height!==940){await p.setViewportSize({width,height:940});await p.waitForTimeout(360)}
      }
      const pick=async (q,item)=>{
        const cell=board.locator('fieldset').nth(q).getByRole('checkbox',{name:item,exact:true})
        if(touch)await cell.tap()
        else {await cell.focus();await cell.press('Space')}
      }
      const test=async (first,second,mean,exact,pooled)=>{
        const got=await board.evaluate(el=>({
          selected:[...el.querySelectorAll('fieldset')].map(group=>
            [...group.querySelectorAll('input:checked')].map(n=>n.value).join('')),
          scores:[...el.querySelectorAll('[role=status] strong')].map(x=>x.textContent.trim()),
          spill:Math.max(...[el,...el.querySelectorAll('fieldset, label, button, .totals')].map(n=>n.scrollWidth-n.clientWidth)),
          page:document.documentElement.scrollWidth-innerWidth,
          focus:document.activeElement?.tagName
        }))
        check(got.spill<=1 && got.page<=1 && got.selected.join('/')===first+'/'+second &&
          got.scores.join('|')===[mean,exact+' / 2',pooled].join('|'),[width,first,second,got])
        info.states.push(got)
      }
      await test('DE','D','50%',1,'57.1%')
      await shot('sheet-a')
      await choose('乙卷')
      await test('BD','CE','50%',0,'50%')
      await shot('sheet-b')
      await choose('清空')
      await test('','','0%',0,'0%')
      for(const c of 'DE')await pick(0,c)
      await test('DE','','50%',1,'66.7%')
      for(const c of 'BC')await pick(1,c)
      await test('DE','BC','100%',2,'100%')
      await choose('甲卷')
      await pick(1,'E')
      await test('DE','DE','50%',1,'50%')
      await choose('甲卷')
      await test('DE','D','50%',1,'57.1%')
      info.reset=true
      await follow('Lab42 逐行复算',lab)
      const answer=main.locator('details summary').filter({hasText:'为什么第三行'})
      await press(answer)
      check(await answer.evaluate(el=>el.parentElement.open && el.parentElement.innerText.includes('4/6')),'Lab42')
      info.answer=true
      await follow('Gemini 专题的五个节点',layers)
      await open(live)
      await follow('转写和说话人归属',who)
      await follow('两段课堂转写',live)
      await follow('打断时的播放队列',stop)
      await follow('课堂里的实时字幕与对话',live)
      visits.push(info)
    }finally{await ctx.close()}
  }
  return {visits,errors,pictures}
}
