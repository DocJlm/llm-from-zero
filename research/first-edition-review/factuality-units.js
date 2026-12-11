async page=>{
  const config=__CONFIG__
  const {base,work}=config
  const pages=["models/gpt6-factuality","papers/gpt62-system-cards","labs/factuality-units"]
  const targets=[[["A 每份三条","51 份各一条"],["告知读者","仍只需要找一人"],["拿图 25","每题采样次数"]],[["保持字符数不动","62.18"],["两份名单各有 7 份","交集至少 5 份"],["南门写成北门的比例","会话怎样入选"]],[["两份都不能评分","覆盖率为零"],["两台机器各算出","合并结果是 1/10"],["哪几种长短关系","B 较短 105 对"]]]
  const extra=[[["独立路线有 72 段，每段九帧，为什么只统计到 576 帧？","给定条件"],["把面积的要求完全拿掉，会救回几帧？","高度没过"],["没有 empty，也没有 valid，横向平均误差能写零吗？","有效帧数为分母"]],[["两边各对 152 道，同时答对的有几道？","余下 176"],["每边都留下两张卡，为什么没有一张重合？","完全错开"],["固定每种问题的回答后，恰好错一题的图有几张？","14 张"]],[["两次都有命中，短的那条能证明模型转写对了九吗？","短串命中"],["B6 要改的是哪一格，旧记录还要留吗？","7/12"],["能把字符偏移 23 换算为语音中的第几秒吗？","从零开始"]]]
  const probes=[["同名旧模型在哪一批题上重考","models/gpt6-factuality#which-retest"],["紫色柱子换了位置怎么办","papers/gpt62-system-cards#read-the-legend"],["把四条错消息挪到四张卡上","labs/factuality-units#move-the-errors"],["画出了外接框就算定位成功吗","labs/video-generation#frame-counts"],["同答对一百五十二题的是同一批图吗","labs/unified-multimodal#same-tally"],["少引两个字符就能把分母改对吗","labs/multimodal-evidence-assistant#quote-boundary"]]
  const errors=[],questions=[],links=[],hits=[],downloads=[],layouts=[],states=[]
  const main=page.locator("main .vp-doc")
  const check=(ok,m)=>{if(!ok)throw Error(JSON.stringify(m))}
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  async function visit(slug){
    await page.goto(base+slug)
    await page.waitForFunction(()=>Boolean(document.querySelector('#app')?.__vue_app__))
  }
  for(const width of [320,390,1280]){
    await page.setViewportSize({width,height:900})
    await page.emulateMedia({reducedMotion:'reduce',colorScheme:width===320?'dark':'light'})
    for(const [i,slug] of pages.entries()){
      await visit(slug)
      const anchors=main.locator('a[href$=".zip"]')
      const hrefs=await anchors.evaluateAll(nodes=>nodes.map(n=>[n.innerText.trim(),new URL(n.href).pathname]))
      const count=1
      check(new Set(hrefs.map(v=>v[1])).size===count && hrefs.length===count,[slug,hrefs])
      check(hrefs.at(-1)[1].endsWith('/factuality-units/factuality-units.zip'),hrefs)
      check(hrefs.every(v=>v[1].startsWith('/llm-from-zero/labs/')),hrefs)
      const section=main.locator('[data-units]')
      const buttons=section.locator('button')
      const record=[]
      async function verifyValues(loc,expected){
        const got=(await loc.allTextContents()).map(s=>s.trim())
        check(JSON.stringify(got)===JSON.stringify(expected),[slug,got,expected])
      }
      async function view(){
        const failures=await section.evaluate((el,width)=>{
          const root=document.documentElement,errors=[]
          for(const n of [16,19,22]){
            root.style.setProperty('--ev-doc-font-size',n+'px')
            if(root.scrollWidth!==width)errors.push(['root',n,root.scrollWidth,width])
            for(const x of [el,...el.querySelectorAll('button, input, label, div, .sheet,.group,.choices, .names')]){
              if(x.scrollWidth>x.clientWidth+1)errors.push([n,x.className,x.tagName,x.scrollWidth,x.clientWidth])
            }
          }
          root.style.removeProperty('--ev-doc-font-size')
          return errors
        },width)
        check(!failures.length,[slug,width,failures])
      }
      if(i===0){
        const A=section.locator('input').first(),B=section.locator('input').last()
        for(const [a,b] of [[6,6],[6,5],[1,1],[3,6],[20,6],[20,20]]){
          if(a===6&&b===5)await B.press('ArrowLeft')
          else if(a===1){await A.press('Home');await B.press('Home')}
          else if(a!==6){await A.fill(String(a));await B.fill(String(b))}
          check(+await A.inputValue()===a && +await B.inputValue()===b,[a,b])
          for (const [idx,h,e] of [[0,54,19*a],[1,63,12*b]]) {
            const g=section.locator('.group').nth(idx),s=await g.innerText()
            const per=Math.floor(e/h),extra=e%h
            check(s.includes(e+' 条错，分给 '+h+' 份'),s)
            check(s.includes(per===0?'还差 '+(h-e)+' 条':(h-extra)+' 份各错 '+per+' 条'),s)
            if(extra && per)check(s.includes(extra+' 份各错 '+(per+1)+' 条'),s)
            check(await g.locator('i.given').count()===Math.min(h,e),s)
          }
          await view()
          record.push([a,b])
        }
        await buttons.first().press('Enter')
        check(await A.inputValue()==='6'&&await B.inputValue()==='6','reset')
      }else if(i===1){
        for(const j of [0,2,1]){
          await buttons.nth(j).press('Space')
          check(await section.locator('.both').count()===j,j)
          await verifyValues(section.locator('strong'),['至少一人选了 '+(5-j)+' 份'])
          const text=await section.locator('.notebook').innerText()
          check(text.includes('只有甲选了 '+(3-j)+' 份，只有乙选了 '+(2-j)+' 份'),text)
          await view()
          record.push([j,5-j])
        }
      }else{
        const cells=section.locator('.sheet button')
        async function rates(h,e) {
          await verifyValues(section.locator('strong'),[h+' / 4 · '+h*25+'%',e+' / 16 · '+e*6.25+'%'])
          check(await section.locator('.sheet [aria-pressed=true]').count()===e,[h,e])
          await view()
          record.push([h,e])
        }
        await rates(1,4)
        for (let j=0;j<4;j++){
          await cells.nth(j).press('Enter')
          await rates(j<3?1:0,3-j)
        }
        for(const [idx,h,e] of [[1,4,4],[3,0,0],[0,1,4],[2,3,3]]){
          await buttons.nth(idx).click()
          await rates(h,e)
        }
        await cells.last().press('Space')
        await rates(4,4)
        await cells.last().press('Space')
        await rates(3,3)
      }
      states.push([slug,width,record])
      await page.setViewportSize({width,height:1800})
      await section.evaluate(e=>window.scrollBy({top:e.getBoundingClientRect().top-130,behavior:'instant'}))
      await section.screenshot({path:work+'/'+i+'-'+width+'.png'})
      await page.setViewportSize({width,height:900})
      links.push([slug,width,hrefs])
      if(width===390){
        for(const [j,[label,href]] of hrefs.entries()){
          if(downloads.includes(href.split('/').pop()))continue
          const [file]=await Promise.all([page.waitForEvent("download"),anchors.nth(j).click()])
          const name=href.split('/').pop()
          check(!await file.failure()&&file.suggestedFilename()===name,[label,href])
          await file.saveAs(work+'/'+name)
          downloads.push(name)
        }
      }
      const cards=main.locator('details.check-question')
      check((await cards.count())===targets[i].length,slug)
      for(const [j,[title,answer]] of targets[i].entries()){
        const box=cards.nth(j),button=box.locator('summary')
        check((await button.innerText()).trim().includes(title),[slug,title])
        await button.press('Enter')
        const visible=await box.evaluate(e=>[e.open,e.innerText])
        check(visible[0]&&visible[1].includes(answer),[title,answer,visible[1]])
        const bad=await box.evaluate((e,width)=>{
          const out=[]
          const root=document.documentElement
          for(const size of [16,19,22]){
            root.style.setProperty('--ev-doc-font-size',size+'px')
            if(root.scrollWidth!==width||e.scrollWidth>e.clientWidth+1)out.push([size,root.scrollWidth,e.scrollWidth,e.clientWidth])
          }
          root.style.removeProperty('--ev-doc-font-size')
          return out
        },width)
        check(!bad.length,[slug,width,title,bad])
        layouts.push([slug,width,j])
        await button.press("Space")
        check(!await box.evaluate(e=>e.open),title)
        questions.push([width,title])
      }
    }
    for(const [i,[q,target]] of probes.slice(3).entries()){
      const slug=target.split('#')[0]
      await visit(slug)
      const heading=main.locator('#'+target.split('#')[1])
      check((await heading.innerText()).includes(q),slug)
      const cards=main.locator('details.check-question')
      check((await cards.count())===extra[i].length,slug)
      for(const [j,[title,answer]] of extra[i].entries()){
        const box=cards.nth(j),button=box.locator('summary')
        check((await button.innerText()).trim().includes(title),[slug,title])
        await button.press('Enter')
        const visible=await box.evaluate(e=>[e.open,e.innerText])
        check(visible[0]&&visible[1].includes(answer),[title,answer,visible[1]])
        const bad=await box.evaluate((e,width)=>{
          const out=[]
          const root=document.documentElement
          for(const size of [16,19,22]){
            root.style.setProperty('--ev-doc-font-size',size+'px')
            if(root.scrollWidth!==width||e.scrollWidth>e.clientWidth+1)out.push([size,root.scrollWidth,e.scrollWidth,e.clientWidth])
          }
          root.style.removeProperty('--ev-doc-font-size')
          return out
        },width)
        check(!bad.length,[slug,width,title,bad])
        layouts.push([slug,width,j])
        await button.press("Space")
        check(!await box.evaluate(e=>e.open),title)
        questions.push([width,title])
      }
    }
    for(const [query,destination] of probes){
      await visit('')
      await page.getByRole('button',{name:'搜索教程'}).click()
      const search=page.locator('.VPLocalSearchBox')
      await search.locator('input[type=search]').fill(query)
      const result=search.locator('a.result').first()
      await result.focus()
      await result.press('Enter')
      await page.waitForURL(base+destination)
      await main.locator('#'+destination.split('#')[1]).waitFor()
      hits.push([width,query,destination])
    }
  }
  check(!errors.length,errors)
  return {errors,questions,links,hits,downloads,layouts,states}
}
