async page=>{
  const {base,folder,lesson,guide,anchors}=__CFG__
  const ok=(x,note)=>{if(!x)throw Error(JSON.stringify(note))}
  const visits=[],pictures=[],errors=[]
  for(const [width,size] of [[320,22],[390,17],[768,22],[1280,17]]){
    const dark=width===320||width===768
    const ctx=await page.context().browser().newContext({viewport:{width,height:940},reducedMotion:'reduce',colorScheme:dark?'dark':'light'})
    try{
      const p=await ctx.newPage()
      p.setDefaultTimeout(18000)
      p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push([m.text().slice(0,170),m.location()?.url?.slice(-100)])})
      p.on('pageerror',e=>errors.push(e.message.slice(0,140)))
      p.on('response',r=>{if(r.status()>=400)errors.push([r.status(),r.url().slice(-120)])})
      const [section,entry,example]=anchors
      const target=async(path,id)=>{
        await p.waitForFunction(x=>decodeURIComponent(location.href)===x,base+path+'#'+id)
        const el=p.locator('main #'+id)
        await el.waitFor()
        await p.evaluate(()=>document.fonts.ready.then(()=>true))
        await p.waitForTimeout(600)
        const {y}=await el.boundingBox()
        ok(y>=42&&y<420,{width,id,y})
        return y
      }
      await p.goto(base+lesson+'#'+section)
      const yLesson=await target(lesson,section)
      if(size===22){
        const settings=p.getByRole('button',{name:'阅读设置',exact:true})
        await settings.click()
        await p.getByRole('slider',{name:/字号/}).press('End')
        await settings.click()
      }
      await p.getByRole('link',{name:'显存计算器',exact:true}).first().press('Enter')
      const yCalc=await target(guide,entry)
      await p.waitForFunction(n=>getComputedStyle(document.querySelector('main .vp-doc p')).fontSize===n+'px',size)
      const form=p.locator('main .memory-estimator')
      const button=name=>form.getByRole('button',{name,exact:true})
      const num=name=>form.getByRole('spinbutton',{name})
      const pick=name=>form.getByRole('combobox',{name})
      const tap=async name=>{if(dark)await button(name).press('Enter');else await button(name).click()}
      const status=form.getByRole('status')
      const preset='1T · 分到 1024 卡'
      const options=['只算分片','聚集一组','同时放两组']
      const alert=form.getByRole('alert')
      const text=async el=>(await el.innerText()).replace(/\s+/g,'')
      const original=await text(status)
      await tap(preset)
      const amount=num(/^单设备可用容量/)
      const unit=pick(/^容量单位/)
      const group=num(/^每组参数个数/)
      const params=num(/^基座总参数量/),ranks=num(/^数据并行进程数/)
      const stage=pick(/^状态分片/)
      const shot=async (selector,label)=>{
        const pane=form.locator(selector)
        await pane.evaluate(x=>x.scrollIntoView({block:'center',behavior:'instant'}))
        await p.waitForTimeout(200)
        const file=label+'-'+width+'.png'
        await pane.screenshot({path:folder+'/'+file,animations:'disabled'})
        pictures.push({file,width})
      }
      const quantity=(n,base)=>Math.abs(n/base)>0&&Math.abs(n/base)<0.001?'小于0.001':Math.abs(n/base).toLocaleString('zh-CN',{minimumFractionDigits:3,maximumFractionDigits:3})
      const GiB=2**30
      let units=0,grid=0,alerts=0,exact=0,overflow=0,markerOverhang=0
      const inspect=async(bytes,cap,gather=0,extra=0)=>{
        const got=await status.evaluate(el=>{
          const app=el.closest('.memory-estimator')
          const out=Math.max(document.documentElement.scrollWidth-innerWidth,-app.getBoundingClientRect().left,app.getBoundingClientRect().right-innerWidth,
            ...Array.from(app.querySelectorAll('fieldset,div:not(.capacity-strip),label,button,strong'),x=>x.scrollWidth-x.clientWidth))
          const strip=app.querySelector('.capacity-strip')
          const mark=strip.querySelector('.mark')
          const pageOverflow=document.documentElement.scrollWidth-innerWidth
          const marker=strip.scrollWidth-strip.clientWidth
          const right=mark.getBoundingClientRect().right-strip.getBoundingClientRect().right
          const bars=Array.from(app.querySelectorAll('.capacity-strip i'),e=>parseFloat(e.style.width||e.style.left))
          return {body:el.innerText.replace(/\s+/g,''),bars,out,marker,pageOverflow,right,rows:app.querySelectorAll('.account-row').length}
        })
        const diff=cap-bytes
        const target=diff===0?'刚好占满容量':(diff>0?'剩余空间为':'超出容量的部分为')+quantity(diff,GiB)+'GiB'
        ok(got.body.includes(quantity(bytes,GiB)+'GiB')&&got.body.includes(quantity(bytes,1e9)+'GB')&&got.body.includes(target),{got,bytes,cap,gather,extra,target,width})
        const lengths=[bytes-gather-extra,gather,extra,cap].map(n=>n/Math.max(bytes,cap)*100)
        ok(got.bars.length===4&&got.bars.every((v,i)=>Math.abs(v-lengths[i])<0.001),{lengths,got})
        overflow=Math.max(overflow,got.out)
        markerOverhang=Math.max(markerOverhang,got.marker)
        ok(got.pageOverflow===0&&got.out<=0&&got.marker<=1&&got.right<=1.1,{got,width})
        return got
      }
      ok(await amount.inputValue()==='16'&&await unit.inputValue()==='GiB'&&await ranks.inputValue()==='1024',width)
      const baseState=15625000000
      for(const scale of ['GiB','GB']){
        await unit.selectOption(scale)
        ok(await amount.inputValue()==='16','unit rewrote amount')
        for(const [i,label] of options.entries()){
          await tap(label)
          ok(await button(label).getAttribute('aria-pressed')==='true',label)
          const got=await inspect(baseState+i*GiB,16*(scale==='GB'?1e9:GiB),i*GiB)
          ok(got.rows===(i===0?4:5),got)
          if(i===2&&scale==='GiB'){
            await shot('.group-budget','groups')
            await shot('.result-summary','budget')
          }
          units++
        }
      }
      const bad=async (box,value,msg)=>{
        await box.fill(value)
        await alert.waitFor()
        ok((await alert.innerText()).includes(msg)&&await status.count()===0,await alert.innerText())
        alerts++
      }
      await bad(group,'500000000001','超过模型大小')
      await bad(group,'','请填写每组参数个数')
      await group.fill('268435456')
      await bad(ranks,'1','至少两个进程')
      await ranks.fill('1024')
      await unit.selectOption('GiB')
      const extra=num(/^自行补充/)
      await extra.fill('0.25')
      await inspect(baseState+1.25*GiB,16*GiB,GiB,0.25*GiB)
      await stage.selectOption('2')
      ok(await group.count()===0,'inactive buffers')
      await inspect(2013671875000+0.25*GiB,16*GiB,0,0.25*GiB)
      await stage.selectOption('3')
      ok(await button('只算分片').getAttribute('aria-pressed')==='true','persistent groups')
      await tap(preset)
      for(const delta of [-1,0,1]){
        await amount.fill(String((baseState+delta)/GiB))
        await inspect(baseState,baseState+delta)
        exact++
      }
      await amount.fill('16')
      for(const count of [7.5,128,1000]){
        await params.fill(String(count))
        for(const n of [1,4,16,64,256,1024]){
          await ranks.fill(String(n))
          for(const z of [1,2,3]){
            await stage.selectOption(String(z))
            const per=BigInt(count*1e9)
            const replicas=BigInt(n)
            const bytes=Number(per*BigInt([0,4,2,0][z])*replicas+per*BigInt([0,12,14,16][z]))/n
            const got=await inspect(bytes,16*GiB)
            ok(got.rows===4,got)
            grid++
          }
        }
      }
      await tap('聚集一组')
      await pick(/^任务/).selectOption('inference')
      ok(await form.locator('.group-budget').count()===0,'inference')
      await inspect(2e12+GiB/2,16*GiB)
      await tap('1B · 四卡 ZeRO-3')
      await inspect(4e9,24*GiB)
      await tap('7B · 4 位基座 LoRA')
      await inspect(3.5e9+16e7,24*GiB)
      await tap('改成 MHA')
      await inspect(14e9+2*GiB,24*GiB)
      await tap('重置')
      ok(await text(status)===original,'reset')
      await p.getByRole('link',{name:'万亿参数的分片练习',exact:true}).press('Enter')
      const yExample=await target(guide,example)
      await p.locator('main a[href$="#zero-capacity"]').first().press('Enter')
      const yBack=await target(lesson,section)
      await p.getByRole('link',{name:'核对逐项结果',exact:true}).press('Enter')
      const yAnswer=await target(guide,example)
      const found=[]
      for(const [term,path,id] of [['论文里的 15.6 GB',lesson,section],['每卡还要放得下一组权重',guide,example]]){
        await p.getByRole('button',{name:'搜索教程',exact:true}).click()
        const search=p.locator('.VPLocalSearchBox')
        await search.locator('input[type=search]').fill(term)
        const url=base+path+'#'+id
        await p.waitForFunction(link=>document.querySelector('.VPLocalSearchBox a.result')?.href===link,url,{timeout:24000})
        await search.locator('a.result').first().click()
        found.push([term,id,await target(path,id)])
      }
      visits.push({width,size,dark,units,grid,alerts,exact,overflow,markerOverhang,yLesson,yCalc,yExample,yBack,yAnswer,found})
    }finally{await ctx.close()}
  }
  return {visits,pictures,errors}
}
