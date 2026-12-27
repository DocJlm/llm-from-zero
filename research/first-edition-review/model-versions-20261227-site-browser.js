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
      const guide=root+'models/seed-spatial'
      const depth=root+'papers/depth-anything-3#da3-version-count'
      const compute=root+'papers/cola#cola-compute'
      const cdp=await ctx.newCDPSession(p)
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
      await p.goto(guide)
      const prefs=p.getByRole('button',{name:'阅读设置',exact:true})
      await prefs.waitFor()
      if(font===22){
        await prefs.click()
        await p.getByRole('slider',{name:/字号/}).press('End')
        await prefs.click()
      }


      await follow('两张表逐列计分',depth)
      const label='从头到尾只用 Giant'
      const table=main.locator('table').filter({hasText:label})
      check(await table.count()===1,label)
      const cells=await table.evaluate(el=>[...el.rows].slice(1).map(row=>[...row.cells].slice(1).map(td=>td.textContent.trim())))
      check(cells.flat().join('|')==='17/20|18/20|18/20|19/20',cells)
      await table.evaluate(t=>t.scrollIntoView({block:'center',behavior:'instant'}))
      await p.waitForTimeout(450)
      const probe=()=>table.evaluate(t=>{
        let area=t
        while(area&&!(area.scrollWidth>area.clientWidth+1&&['auto','scroll'].includes(getComputedStyle(area).overflowX))){
          area=area.parentElement
        }
        if(!area)area=t
        const r=area.getBoundingClientRect(), box=t.getBoundingClientRect()
        const l=Math.max(0,r.left),u=Math.min(r.right,innerWidth)
        const rows=Array.from(t.rows)
        const visible=col=>rows.every(row=>{
          const q=row.cells[col<0?row.cells.length-1:col].getBoundingClientRect()
          return q.left>=l-1 && q.right<=u+1
        })
        return {l,u,y:Math.min(670,Math.max(235,(box.top+box.bottom)/2)),
          pageX:window.scrollX,pageY:window.scrollY,spill:document.documentElement.scrollWidth-innerWidth,
          wide:Math.max(0,area.scrollWidth-area.clientWidth),offset:area.scrollLeft,
          first:visible(0),last:visible(-1),rows:rows.length}
      })
      const before=await probe()
      check(before.first && before.offset<=1 && before.pageX===0 && before.spill<=1,[label,before])
      const swipe=async reverse=>{
        const a=reverse?before.l+22:before.u-22
        const b=reverse?before.u-22:before.l+22
        const touch=async (type,x)=>cdp.send('Input.dispatchTouchEvent',{
          type,touchPoints:type==='touchEnd'?[]:[{x,y:before.y,id:7,radiusX:2,radiusY:2}]
        })
        await touch('touchStart',a)
        for(let step=1;step<=12;step++){
          await touch('touchMove',a+(b-a)*step/12)
          await p.waitForTimeout(23)
        }
        await touch('touchEnd',b)
        await p.waitForTimeout(680)
      }
      const find=async last=>{
        let state=await probe(),steps=0
        while((last?!state.last:!state.first)&&steps<6){
          check(touch,'unexpected desktop spill')
          await swipe(!last)
          state=await probe()
          steps++
          check(state.spill<=1&&state.pageX===0&&Math.abs(state.pageY-before.pageY)<3,[state,before])
        }
        check(last?state.last:state.first,[label,width,last,state,before])
        return {state,steps}
      }
      const end=await find(true)

      const shot=async name=>{
        const file=name+'-'+width+'.png'
        await p.screenshot({path:folder+'/'+file})
        pictures.push({width,file})
      }
      await shot('column')
      const start=await find(false)
      info.table={width:before.wide,rows:before.rows,cells,swipes:[end.steps,start.steps],
        end:end.state.last,start:start.state.first,back:start.state.offset}
      const show=async (prompt, words)=>{
        const el=main.locator('details summary').filter({hasText:prompt})
        await press(el)
        await p.waitForTimeout(380)
        check(await el.evaluate((q,all)=>q.parentElement.open && all.every(x=>q.parentElement.innerText.includes(x)),words),prompt)
        await el.evaluate(q=>q.parentElement.scrollIntoView({block:'center',behavior:'instant'}))
        await p.waitForTimeout(400)
        check(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'overflow')
      }
      await show('领先 18/20',['v1','v2','AUC30'])
      await p.goto(root+'models/seed-continuous')
      await follow('沿表格纵向比较规模，再横向比较方法',compute)
      await show('同一份表里',['4.1','4.3','LLaDA'])
      await shot('margin')
      info.answer=true
      visits.push(info)
    }finally{await ctx.close()}
  }
  return {visits,errors,pictures}
}
