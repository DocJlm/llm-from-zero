async page=>{
  const {base,folder,paths,corrected}=__CONFIG__
  let evidence
  const errors=[],pictures=[],cases=[],tables=[],reading=[]
  const check=(ok,context)=>{if(!ok)throw Error(JSON.stringify(context))}
  const context=await page.context().browser().newContext({viewport:{width:320,height:950},reducedMotion:'reduce',hasTouch:true})
  try {
    const p=await context.newPage()
    p.setDefaultTimeout(24000)
    p.on('pageerror',e=>errors.push(e.message.slice(0,140)))
    p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text().slice(0,140))})
    p.on('response',r=>{if(r.status()>=400)errors.push(r.status())})
    p.on('request',r=>{if(/^https?:/.test(r.url())&&!r.url().startsWith(base))errors.push('external')})
    const visit=async(id,fragment='')=>{
      await p.goto(base+paths[id]+fragment,{waitUntil:'networkidle'})
      await p.locator('main '+(fragment||'h1')).first().waitFor({state:'attached'})
      if(id==='clasi'||id==='live')await p.locator('main .seed-audio-lab').first().waitFor()
      await p.evaluate(()=>document.fonts.ready)
      check(await p.locator('main .katex-error').count()===0,{id})
    }
    const size=async(width,font)=>{
      await p.setViewportSize({width,height:950})
      await p.evaluate(n=>document.documentElement.style.setProperty('--ev-doc-font-size',n+'px'),font)
      await p.evaluate(()=>document.fonts.ready)
    }
    const shot=async(el,file)=>{
      await el.evaluate(t=>t.scrollIntoView({block:'center',behavior:'instant'}))
      await el.screenshot({path:folder+'/'+file,animations:'disabled'})
      pictures.push({file})
    }
    const widths=[320,390,768,1280], fonts=[17,22]
    await visit(104,'#handbook-budget')
    const card=p.locator('main .handbook')
    await card.waitFor()
    const groups=card.getByRole('group')
    const orders=['v1 在前','v2 在前','漏掉 v2']
    const sets=['v1 v2 form','v2 v1 form','v1 form']
    const costs={v1:24,v2:32,form:14}
    const labels={v1:'课程安排 v1',v2:'课程安排 v2',form:'报名说明'}
    const received=[['v1 form','v1 v2','v1 v2 form'],['v2 form','v2 v1','v2 v1 form'],['v1 form','v1 form','v1 form']]
    const used=[[38,56,70],[46,56,70],[38,38,38]]
    const budgets=[50,56,70]
    const inspect=async()=>card.evaluate(t=>{
      const all=(s,r=t)=>Array.from(r.querySelectorAll(s))
      const texts=s=>all(s).map(n=>n.textContent.trim())
      const overflow=all('button,.setting,li,li>span,.total,.strip, .strip>span, p').filter(n=>n.scrollWidth>n.clientWidth+1)
      return {
        selected:texts('[aria-pressed=true]'),total:t.querySelector('.total strong').textContent,
        lines:all('li').map(li=>[...Array.from(li.children).map(n=>n.textContent.trim()),li.classList.contains('skipped')]),
        shown:texts('.input p span'),numbers:texts('.strip span'),input:texts('.input p'),
        status:t.querySelector('p[role=status][aria-atomic=true]').textContent,
        height:Math.min(...all('button').map(b=>b.getBoundingClientRect().height)),
        overflow:overflow.map(n=>n.textContent.trim()),page:document.documentElement.scrollWidth-innerWidth
      }
    })
    const initial=await inspect()
    check(initial.total==='已用 38 / 50'&&initial.status.includes('26'),initial)
    for(const width of widths)for(const font of fonts){
      await size(width,font)
      const touch=width<768
      const activate=async el=>{
        if(touch)await el.tap()
        else {await el.focus();await el.press('Enter');check(await el.evaluate(n=>n===document.activeElement),'lost focus')}
      }
      let checked=0
      for(const [i,order] of orders.entries()){
        await activate(groups.nth(0).getByRole('button',{name:order,exact:true}))
        for(const [j,budget] of budgets.entries()){
          await activate(groups.nth(1).getByRole('button',{name:String(budget),exact:true}))
          const s=await inspect()
          const chosen=received[i][j].split(' ')
          let left=budget
          const lines=sets[i].split(' ').map(id=>{
            const skip=!chosen.includes(id)
            if(!skip)left-=costs[id]
            return [labels[id],costs[id]+' 格',skip?'跳过':'放入','余 '+left,skip]
          })
          const matched=(x,y)=>JSON.stringify(x)===JSON.stringify(y)
          check(matched(s.selected,[order,String(budget)])&&matched(s.lines,lines)&&
            matched(s.shown,chosen.map(k=>labels[k]))&&matched(s.numbers,chosen.map(k=>String(costs[k])))&&
            s.total==='已用 '+used[i][j]+' / '+budget&&s.status.includes(i===2?'没有 v2':i===0&&j===0?'26':'周五 19:30')&&
            s.height>=44&&!s.overflow.length&&!s.page,{width,font,i,j,s,lines})
          if(i===2)check(matched(s.input,initial.input),'input drift')
          checked++
          if(width===320&&i===0&&j===0&&font===22)await shot(card,'narrow.png')
          if(width===768&&i===1&&j===1&&font===17)await shot(card,'both.png')
        }
      }
      await activate(card.getByRole('button',{name:'还原',exact:true}))
      const restored=await inspect()
      check(restored.status===initial.status&&restored.total===initial.total&&
        restored.selected.join('/')===initial.selected.join('/'),restored)
      cases.push({width,font,touch,checked})
    }
    for(const id of [103,106]){
      await visit(id,id===106?'#qwen-weight-bytes':'')
      const table=p.locator('main .model-comparison.compact-numbers table').filter({hasText:id===103?'刚读到哪一块':'16.38 GB'})
      const expected=id===103?['助手开始','80','%']:['16.38 GB','61.06 GB']
      for(const width of [320,360,390,540,541,768,1024,1280])for(const font of fonts){
        await size(width,font)
        const state=await table.evaluate(t=>{
          const split=[]
          const cells=[...t.querySelectorAll('tbody td:nth-child(2)')].map(n=>{
            const range=document.createRange()
            range.selectNodeContents(n)
            if([...range.getClientRects()].filter(r=>r.width&&r.height).length!==1)split.push(n.textContent)
            return n.textContent
          })
          const r=t.getBoundingClientRect()
          const clipped=[...t.querySelectorAll('th,td')].filter(n=>n.scrollWidth>n.clientWidth+1)
          return {cells,split,clipped:clipped.length,page:document.documentElement.scrollWidth-innerWidth,
            overflow:t.scrollWidth-t.clientWidth,outside:r.left<0||r.right>innerWidth+1}
        })
        check(state.cells.join('|')===expected.join('|')&&!state.split.length&&!state.page&&!state.outside&&
          !state.clipped&&!state.overflow,{width,font,id,state})
        tables.push([id,width,font,state.cells.length])
        if(width===320&&font===22)await shot(table,'table-'+id+'.png')
      }
    }
    for(const [id,fragment,text] of [[403,'#hold-one-branch','第二项用'],[1001,'#two-averages','六个位置同权'],[108,'#rate-comparison','学习率']]){
      await visit(id,fragment)
      const main=p.locator('main')
      check((await main.innerText()).includes(text),id)
      for(const width of widths)for(const font of fonts){
        await size(width,font)
        const result=await main.evaluate(el=>({width:document.documentElement.scrollWidth-innerWidth,
          errors:el.querySelectorAll('.katex-error').length,details:el.querySelectorAll('details').length}))
        check(result.width===0&&result.errors===0&&result.details>0,{id,width,font,result})
        reading.push([id,width,font,result.details])
      }
      if(id===1001)check(await main.locator('a[href*="prompt-retrieval-finetuning#handbook-budget"]').count()>=1,id)
    }
    if(corrected){
      await p.goto(base+'zh-cn/labs/stock-infilling#stock-first-tie',{waitUntil:'networkidle'})
      await p.locator('main #stock-first-tie').waitFor()
      for(const width of [320,1280]){
        await size(width,22)
        const main=p.locator('main')
        check((await main.innerText()).includes('正确数会从 48 变成 0')&&
          await main.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'stock-first-tie')
      }
    }
    await visit('clasi','#interpretation-commit')
    evidence={coverage:[],time:[],gain:[]}
    const read=attr=>p.locator('[data-'+attr+']').innerText()
    const set=(attr,value)=>p.locator('[data-'+attr+']').fill(String(value))
    for(const [policy,n,mean] of [['stable',3,'1.00秒'],['late-tail',3,'3.67秒'],['omit',2,'尚不能计算']]){
      await p.locator('[data-commit-policy]').selectOption(policy)
      await set('commit-time',18)
      const row=[await read('commit-first'),await read('commit-coverage'),await read('commit-mean')]
      check(row.join('|')===['3.00秒',n+' / 3',mean].join('|'),{policy,row})
      evidence.coverage.push(row)
    }
    await p.locator('[data-commit-policy]').selectOption('stable')
    for(const t of [5,6]){
      await set('commit-time',t)
      check(await read('commit-coverage')===(t===5?'1 / 3':'2 / 3'),t)
    }
    await visit('live','#speech-reward')
    for(const [ratio,expected] of [[0.5,1],[1,1],[1.5,0],[2,-1]]){
      await set('reward-ratio',ratio)
      const value=await read('reward-time')
      check(value.endsWith('：'+expected.toFixed(2)),{ratio,value})
      evidence.time.push([ratio,value])
    }
    for(const width of [320,1280]){
      await size(width,22)
      for(const [gain,ratio,ticks] of [[5,.7,0],[5,.8,0],[5,.9,10],[5,1.2,40],[6,.8,-4],[4.5,.8,2]]){
        await set('reward-gain',gain)
        await set('reward-kl',ratio)
        const value=await read('reward-factor')
        const expectedPositive=ticks>0||(!corrected&&gain===5&&ratio===.8)
        const wanted=(ticks/20).toFixed(2)+'；'+(expectedPositive?'本输入仍为正':'失去正系数条件')
        check(value.endsWith(wanted),{gain,ratio,value,wanted})
        evidence.gain.push([width,gain,ratio,value])
        if(width===320&&gain===5&&ratio===.8)await shot(p.locator('[data-reward-factor]').locator('..'),'factor.png')
      }
    }
  }finally{await context.close()}
  return {errors,cases,tables,reading,pictures,evidence}
}
