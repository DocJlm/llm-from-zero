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
      const lesson=root+'course/15-applications/retrieval-answer-evaluation#same-three'
      const lab=root+'labs/code-file-retrieval#binary-gain'
      const paper=root+'papers/bge-m3#query-weights'
      info.answers=[]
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
      const answer=async (phrase,part)=>{
        const box=main.locator('details').filter({hasText:phrase})
        const target=box.locator('summary')
        check(await box.count()===1,[width,phrase])
        await press(target)
        await p.waitForTimeout(340)
        const result=await box.evaluate(el=>({open:el.open,answer:el.innerText,overflow:el.scrollWidth-el.clientWidth}))
        check(result.open&&result.answer.includes(part)&&result.overflow<=1,[result,part])
        info.answers.push({name:phrase,spill:result.overflow})
      }
      await p.goto(root+'course/15-applications/retrieval-answer-evaluation')
      const prefs=p.getByRole('button',{name:'阅读设置',exact:true})
      await prefs.waitFor()
      if(font===22){
        await prefs.click()
        await p.getByRole('slider',{name:/字号/}).press('End')
        await prefs.click()
      }

      await open(lesson)
      const board=p.getByRole('region',{name:'同样四份资料，两张榜单'})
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
      const modes=[['线性','linear',[3,2,1,0]],['指数','exp2_minus_one',[7,3,1,0]],['只看相关','binary',[1,1,1,0]]]
      const orders=['CDAB','DACB']
      const verify=async (index,depth)=>{
        const [name,mode,gain]=modes[index]
        const data=await board.evaluate(el=>{
          const list=selector=>Array.from(el.querySelectorAll(selector),n=>n.innerText.trim())
          const controls=Array.from(el.querySelectorAll('button'))
          const min=Math.min(...controls.map(b=>b.getBoundingClientRect().height))
          const spill=Math.max(document.documentElement.scrollWidth-innerWidth,
            ...Array.from(el.querySelectorAll('button,.line,.numbers,.total,.results,.lead'),b=>b.scrollWidth-b.clientWidth))
          return {selection:list('button[aria-pressed=true]'),labels:list('.scale b'),totals:list('.total b'),
            docs:list('.numbers strong'),points:list('.numbers span'),lead:list('.lead')[0],min,spill,
            out:list('.outside .rank'),limit:list('.limit .rank'),
            bars:Array.from(el.querySelectorAll('.track i'),b=>parseFloat(b.style.width))}
        })
        check(data.spill<=1&&data.min>=43.9,[width,data])
        check(data.selection.join()===[name,'前 '+depth].join()&&data.labels.join()===gain.map((g,i)=>'ABCD'[i]+' '+g).join(),data)
        check(data.out.join()===[1,2,3,4].slice(depth).join()&&data.limit.join()===(depth<4?String(depth):''),data)
        const ratios=[]
        for (const [j,seq] of orders.entries()){
          let total=0,ideal=0
          for(const [i,key] of Array.from(seq).entries()){
            const n=i*2+j
            const contribution=i<depth?gain['ABCD'.indexOf(key)]/Math.log2(i+2):0
            total+=contribution
            if(i<depth)ideal+=gain[i]/Math.log2(i+2)
            check(data.docs[n]===key&&data.points[n]===(i<depth?contribution.toFixed(4):'线外'),[n,key,data])
            check(Math.abs(data.bars[n]-100*contribution/gain[0])<.001,[n,contribution,data.bars])
          }
          const ratio=total/ideal
          if(index<2)check(Math.abs(ratio-reference[j][depth][mode])<1e-12,[mode,j,depth])
          check(data.totals[j]===ratio.toFixed(4),[ratio,data])
          ratios.push(ratio)
        }
        const diff=ratios[0]-ratios[1]
        const lead=diff>0?'甲':'乙'
        check(data.lead==='nDCG@'+depth+'，'+lead+'领先 '+Math.abs(diff).toFixed(4),data.lead)
        return {depth,mode,lead,totals:data.totals,minimum:data.min,spill:data.spill}
      }
      await verify(0,3)
      for(const idx of [0,1,2]){
        await choose(modes[idx][0])
        for(const k of [1,2,3,4]){
          await choose('前 '+k)
          info.states.push(await verify(idx,k))
          if(k===3&&idx<2)await shot(idx?'exponential':'linear')
        }
      }
      await choose('重来')
      await verify(0,3)
      info.reset=true
      await answer('胜负还会换回来吗','第四名')
      await answer('还会选出不同的赢家吗','收益')
      await follow('小票检索用的是哪种标签',lab)
      await answer('为什么这里的分数一个也没变','36 组')
      await follow('同三份资料的胜负',lesson)
      const summary=main.locator('details').filter({hasText:'还会选出不同的赢家吗'})
      if(!(await summary.evaluate(e=>e.open)))await press(summary.locator('summary'))
      await follow('MIRACL 的 18 种语言',paper)
      await answer('为什么不能直接当作题数','31,119')
      await follow('四档增益的对照',lesson)
      visits.push(info)
    }finally{await ctx.close()}
  }
  return {visits,errors,pictures}
}
