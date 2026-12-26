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
      const info={width,font,touch,visits:[],states:[]}
      const guide=base+'zh-cn/resources/memory-ledger'
      const model=base+'zh-cn/models/qwen-hybrid-state#same-label'
      const exercise=base+'zh-cn/labs/qwen3'
      const segment=base+'zh-cn/course/05-text-language/tokenizers-and-bpe#qwen4-segments'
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
      await p.goto(guide+'#qwen-storage')
      const entry='两代 35B-A3B 的分片对照图'
      await main.getByRole('link',{name:entry}).waitFor()
      const prefs=p.getByRole('button',{name:'阅读设置',exact:true})
      if(font===22){
        await prefs.click()
        await p.getByRole('slider',{name:/字号/}).press('End')
        await prefs.click()
      }
      await follow(entry,model)
      const chart=main.getByRole('region',{name:'对照三个 35B-A3B 检查点'})
      const control=name=>chart.getByRole('button',{name,exact:true})
      const details=chart.locator('details')
      const toggle=details.locator('summary')
      const capture=async label=>{
        await p.setViewportSize({width,height:Math.max(940,Math.ceil((await chart.boundingBox()).height+245))})
        await chart.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
        await p.waitForTimeout(440)
        const file=label+'-'+width+'.png'
        await chart.screenshot({path:folder+'/'+file,animations:'disabled'})
        pictures.push({file,width})
        await p.setViewportSize({width,height:940})
      }
      await chart.waitFor()
      check(await control('全部张量').getAttribute('aria-pressed')==='true','default part')
      check(await control('GB').getAttribute('aria-pressed')==='true','default unit')
      await capture('all')
      await press(toggle)
      await details.locator('.detail').first().waitFor()
      for(const unit of ['GB','GiB']){
        await press(control(unit))
        for(const [mode,name] of [['total','全部张量'],['table','只看查找表'],['other','扣除查找表']]){
          await press(control(name))
          check(await control(name).getAttribute('aria-pressed')==='true'&&
             await control(unit).getAttribute('aria-pressed')==='true','button')
          check(await chart.locator('[aria-pressed="true"]').count()===2,'mutually exclusive')
          await p.waitForTimeout(120)
          const m=await chart.evaluate(el=>({
            rows:[...el.querySelectorAll('[data-row]')].map(r=>({
              key:r.dataset.row,text:r.querySelector('strong').innerText,
              bars:[...r.querySelectorAll('.track i')].map(i=>i.getBoundingClientRect().width),
              axis:r.querySelector('.track').getBoundingClientRect().width
            })),
            details:[...el.querySelectorAll('.detail')].map(r=>[...r.querySelectorAll('strong')].map(x=>Number(x.textContent.replaceAll(',','')))),
            note:el.querySelector('.result').innerText,
            spill:Math.max(document.documentElement.scrollWidth-innerWidth,...[el,...el.querySelectorAll('.caption,.detail,.modes,.result,button')].map(x=>x.scrollWidth-x.clientWidth))
          }))
          check(m.spill<=1&&m.rows.length===3&&m.details.length===3,[width,m])
          const unitSize=unit==='GB'?1e9:2**30
          const values=[]
          let maxError=0
          for(let i=0;i<3;i++){
            const item=m.rows[i],ref=reference[i]
            const plain=mode==='table'?0:ref.all-ref.table
            const table=mode==='other'?0:ref.table
            const bytes=plain+table
            values.push(bytes)
            check(item.key===ref.key&&item.text===(bytes/unitSize).toFixed(3)+' '+unit,[item,bytes])
            check(JSON.stringify(m.details[i])===JSON.stringify([bytes,ref.all,ref.header,ref.bytes]),m.details[i])
            check(item.axis>130&&item.bars.length===2,'track')
            for (const [j,n] of [plain,table].entries())
              maxError=Math.max(maxError,Math.abs(item.bars[j]-item.axis*n/reference[1].all))
          }
          const result=mode==='table'?'98.1%':((values[1]-values[0])/unitSize).toFixed(3)+' '+unit
          check(maxError<.2&&m.note.includes(result),[maxError,result,m.note])
          info.states.push({unit,mode,spill:m.spill,maxError:+maxError.toFixed(4),labels:m.rows.map(x=>x.text)})
        }
      }
      await press(toggle)
      await press(control('只看查找表'))
      await capture('table')
      const question=main.locator('details').filter({hasText:'FP8 每个数用一字节'})
      await press(question.locator('summary'))
      await follow('分片复算练习',exercise+'#qwen4-scales')
      check(await main.locator('pre').filter({hasText:'scales = 2_015_232'}).count()===1,'exercise')
      await follow('两代 35B-A3B 对照图',model)
      await p.goto(segment)
      await measure(segment)
      await follow('Qwen4 的两份分词示例',exercise+'#qwen4-pieces')
      const table=main.locator('table').filter({hasText:'361、26003、29'})
      check((await table.innerText()).includes('220、13314、741、29'),'token IDs')
      await follow('特殊编号与普通文字',segment)
      visits.push(info)
    }finally{await ctx.close()}
  }
  return {visits,errors,pictures}
}
