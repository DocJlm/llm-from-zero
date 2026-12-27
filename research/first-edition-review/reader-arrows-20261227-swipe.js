async page => {
  const {base,folder}=__CFG__
  const visits=[],errors=[],pictures=[]
  const check=(test,why)=>{if(!test)throw Error(JSON.stringify(why))}
  const tables=[
    ['labs/practice-audit#two-thresholds','summary.met_count'],
    ['course/04-neural-networks/data-and-batches#which-three','没收到的记录'],
    ['course/12-training-systems/data-parallel-training#count-presentations','按六次实际读取统计']
  ]
  for(const width of [320,390]){
    const ctx=await page.context().browser().newContext({
      viewport:{width,height:940},colorScheme:width===320?'dark':'light',
      hasTouch:true,reducedMotion:'reduce'
    })
    try {
      const p=await ctx.newPage()
      const cdp=await ctx.newCDPSession(p)
      p.setDefaultTimeout(25000)
      p.on('pageerror',e=>errors.push(e.message.slice(0,120)))
      p.on('console',m=>{if(m.type()==='error')errors.push(m.text().slice(0,120))})
      p.on('response',r=>{if(r.status()>=400)errors.push(r.status())})
      await p.goto(base+tables[0][0])
      const settings=p.getByRole('button',{name:'阅读设置',exact:true})
      await settings.tap()
      await p.getByRole('slider',{name:/字号/}).press('End')
      await settings.tap()
      for(const [i,[url,label]] of tables.entries()){
        if(i)await p.goto(base+url)
        const table=p.locator('main .vp-doc table').filter({hasText:label})
        await table.waitFor()
        check(await table.count()===1,label)
        await p.waitForFunction(()=>getComputedStyle(document.querySelector('main .vp-doc p')).fontSize==='22px')
        await p.evaluate(()=>document.fonts.ready.then(()=>true))
        await p.waitForTimeout(480)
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
            await swipe(!last)
            state=await probe()
            steps++
            check(state.spill<=1&&state.pageX===0&&Math.abs(state.pageY-before.pageY)<3,[state,before])
          }
          check(last?state.last:state.first,[label,width,last,state,before])
          return {state,steps}
        }
        const end=await find(true)
        if(!i){
          const file='swipe-end-'+width+'.png'
          await p.screenshot({path:folder+'/'+file})
          pictures.push({width,file})
        }
        const start=await find(false)
        visits.push({width,label,rows:before.rows,overflow:before.wide,start:before.offset,
          end:end.state.offset,back:start.state.offset,swipes:[end.steps,start.steps],page:end.state.pageX})
      }
    }finally{await ctx.close()}
  }
  return {visits,errors,pictures}
}
