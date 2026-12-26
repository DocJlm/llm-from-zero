async page=>{
  const {base,folder,examples,cases,targets}=__CFG__
  const visits=[],pictures=[],errors=[]
  const ok=(x,note)=>{if(!x)throw Error(JSON.stringify(note))}
  for(const [width,size] of [[320,22],[390,17],[768,22],[1280,17]]){
    const ctx=await page.context().browser().newContext({viewport:{width,height:1000},reducedMotion:'reduce',colorScheme:size===22?'dark':'light'})
    try{
      const p=await ctx.newPage()
      p.setDefaultTimeout(22000)
      p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push([m.text().slice(0,180),m.location()?.url?.slice(-98)])})
      p.on('pageerror',e=>errors.push(e.message.slice(0,150)))
      p.on('response',r=>{if(r.status()>=400)errors.push([r.status(),r.url().slice(-120)])})
      const ready=async()=>{
        await p.waitForFunction(n=>getComputedStyle(document.querySelector('main .vp-doc p')).fontSize===n+'px',size)
        await p.evaluate(()=>document.fonts.ready.then(()=>true))
      }
      const shoot=async (el,name)=>{
        const file=name+'-'+width+'.png'
        const height=(await el.boundingBox()).height
        if(height>830)await p.setViewportSize({width,height:Math.ceil(height)+310})
        await el.evaluate(e=>e.scrollIntoView({block:'center',behavior:'instant'}))
        await p.waitForTimeout(320)
        await el.screenshot({path:folder+'/'+file,animations:'disabled'})
        pictures.push({file,width})
        if(height>830)await p.setViewportSize({width,height:1000})
      }
      const [[early,[first]],[advanced,[second]]]=Object.entries(targets)
      const route=(chapter,id)=>base+chapter+'#'+id
      const positions=[]
      const arrive=async(chapter,id)=>{
        await p.waitForURL(route(chapter,id))
        const title=p.locator('main #'+id)
        await title.waitFor()
        await ready()
        await p.waitForTimeout(700)
        const y=(await title.boundingBox()).y
        ok(y>=40&&y<410,{id,width,y})
        positions.push(y)
      }
      let snippets=0
      const checkCode=async text=>{
        const blocks=await p.locator('main .language-python pre code').allTextContents()
        ok(blocks.filter(code=>code.trim()===text).length===1,{width,page:p.url(),python:blocks.length})
        snippets++
      }
      await p.goto(route(early,first))
      const settings=p.getByRole('button',{name:'阅读设置',exact:true})
      await settings.waitFor()
      if(size===22){
        await settings.click()
        await p.getByRole('slider',{name:/字号/}).press('End')
        await settings.click()
      }
      await ready()
      await checkCode(examples[0])
      const panel=p.getByRole('region',{name:'倒序读取练习记录'})
      const data=panel.getByRole('group',{name:'选择记录'}).getByRole('button')
      const mode=panel.getByRole('group',{name:'选择循环'}).getByRole('button')
      const reset=panel.getByRole('button',{name:'重来'})
      const back=panel.getByRole('button',{name:'上一步'})
      const next=panel.getByRole('button',{name:'下一步'})
      ok(await data.count()===4&&await mode.count()===3,'controls')
      let states=0,readCases=0,maxOverflow=0
      const examine=async (i,step)=>{
        const r=cases[i]
        const visits=r.printed.slice(0,step)
        const fail=step>r.printed.length
        const k=i%3
        const value=visits.at(-1)?.[2]??0
        const finished=step===r.printed.length+Number(r.indexError!==null)
        const a=await panel.evaluate(el=>{
          const txt=q=>el.querySelector(q).textContent.trim()
          const all=q=>Array.from(el.querySelectorAll(q))
          const boxes=[el,...all('button,.expression,.rail,.slot,.numbers,[role=status]')]
          return {
            expr:txt('.expression code'),sum:all('.numbers b').map(e=>e.textContent),
            disabled:all('.controls button').map(b=>b.disabled),
            slots:all('.slot').map(b=>[b.querySelector('b').textContent,b.querySelector('small').textContent]),
            err:txt('[role=status]').includes('IndexError'),
            choices:all('[role=group]').map(x=>Array.from(x.children).findIndex(b=>b.getAttribute('aria-pressed')==='true')),
            overflow:Math.max(document.documentElement.scrollWidth-innerWidth,...boxes.map(el=>el.scrollWidth-el.clientWidth)),
            min:Math.min(...all('button').map(el=>el.getBoundingClientRect().height))
          }
        })
        const exp=r.input.map((s,j)=>[String(s),visits.at(-1)?.[0]===j?'刚读':visits.some(x=>x[0]===j)?'已读':'未读'])
        ok(JSON.stringify(a.slots)===JSON.stringify(exp)&&a.err===fail,{i,step,a,exp,width})
        ok(a.expr==='range('+(r.input.length-(k===2?0:1))+', '+(k===0?-1:0)+', -1)',a)
        ok(a.choices.join()===[Math.floor(i/3),k].join()&&a.disabled.join()===[!step,!step,finished].join(),a)
        ok(a.sum[0]===visits.length+' / '+r.input.length&&a.sum[1]===String(value),a)
        ok(a.min>=43.9&&a.overflow<=1,{width,size,i,step,a})
        maxOverflow=Math.max(maxOverflow,a.overflow)
        states++
      }
      for(let i=0;i<cases.length;i++){
        if(i%3===0)await data.nth(Math.floor(i/3)).press('Enter')
        await mode.nth(i%3).press('Space')
        await examine(i,0)
        const count=cases[i].printed.length+Number(cases[i].indexError!==null)
        for(let k=1;k<=count;k++){
          await next.press(k%2?'Enter':'Space')
          await examine(i,k)
          if(i===0&&k===2)await shoot(panel,'mid')
        }
        if(i===4)await shoot(panel,'miss')
        if(count){
          await back.press('Enter')
          await examine(i,count-1)
          await reset.press('Space')
          await examine(i,0)
        }
        readCases++
      }
      const answer=p.locator('main summary').filter({hasText:'合计都是 24'})
      await answer.press('Enter')
      ok((await answer.locator('..').innerText()).includes('24 / 30'),'denominator')
      await p.locator('main a[href$="#'+second+'"]').filter({hasText:'从最后一步往前算分'}).press('Enter')
      await arrive(advanced,second)
      await checkCode(examples[1])
      const question=p.locator('main summary').filter({hasText:'三种循环的最后一列'})
      await question.press('Space')
      const content=await question.locator('..').innerText()
      for(const part of ['1.03，1.5','3.622，5.1','0，5.1','−0.05，5.1'])ok(content.includes(part),part)
      ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'wide page')
      await p.locator('main a[href$="#'+first+'"]').filter({hasText:'先取 1，再取 0'}).press('Enter')
      await arrive(early,first)
      await examine(0,0)
      visits.push({width,size,cases:readCases,states,snippets,maxOverflow,positions,reset:true})
    }finally{await ctx.close()}
  }
  return {visits,pictures,errors}
}
