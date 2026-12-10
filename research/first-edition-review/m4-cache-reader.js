async page=>{
  const {base,work,trace}=__CONFIG__
  const main=page.locator('main .vp-doc')
  const widget=page.getByRole('region',{name:'历史块读取实验'})
  const errors=[], widths=[]
  let code
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  const check=(value,message)=>{if(!value)throw Error(message)}
  async function arrival(path){
    await page.waitForURL(base+path)
    await main.locator('#'+path.split('#')[1]).waitFor()
  }
  async function sizes(width){
    for(const size of [16,19,22]){
      const got=await page.evaluate(s=>{
        document.documentElement.style.setProperty('--ev-doc-font-size',s+'px')
        return [document.documentElement.scrollWidth,getComputedStyle(document.querySelector('main .vp-doc p')).fontSize]
      },size)
      check(got[0]===width && got[1]===size+'px','viewport '+got)
    }
    await page.evaluate(()=>document.documentElement.style.removeProperty('--ev-doc-font-size'))
  }
  for(const width of [320,390,1280]){
    await page.setViewportSize({width,height:900})
    await page.emulateMedia({reducedMotion:'reduce',colorScheme:width===320?'dark':'light'})
    await page.goto(base)
    await page.getByRole('button',{name:'搜索教程'}).click()
    const box=page.locator('.VPLocalSearchBox')
    await box.locator('input[type=search]').fill('为什么提前两层就知道要读什么')
    await box.locator('a.result').filter({hasText:'为什么提前两层就知道要读什么'}).first().click()
    await arrival('models/minimax-m4#two-layer-selection')
    await sizes(width)
    await main.getByRole('link',{name:'固定负载与延迟门槛的对读',exact:true}).click()
    await arrival('papers/mflashkv#latency-gate')
    await sizes(width)
    const seen=await main.locator('pre code').filter({hasText:'for limit in (20, 25)'}).innerText()
    check(!code || code===seen,'printed code differs')
    code=seen
    await main.getByRole('link',{name:'缓存实验第一步',exact:true}).click()
    await arrival('labs/lookahead-kv#cache-walk')
    await sizes(width)
    const capacity=widget.getByLabel('缓存容量')
    const win=widget.getByLabel('可重叠计算窗口')
    const position=widget.getByLabel('请求步')
    let states=0
    for(const run of trace.runs){
      await capacity.selectOption(String(run.capacity))
      for(const w of [0,4,8]){
        await win.selectOption(String(w))
        for(const [i,row] of run.steps.entries()){
          await position.selectOption(String(i))
          const actual=await widget.evaluate(el=>({
            groups:[...el.querySelectorAll('dd')].map(dd=>[...dd.querySelectorAll('.block')].map(s=>Number(s.textContent.trim().split(' ')[1]))),
            bytes:el.querySelector('.bytes').textContent.trim(),
            times:[...el.querySelectorAll('.schedule>div:first-child')].map(v=>v.textContent.trim()),
            bars:[...el.querySelectorAll('.track')].map(t=>[...t.children].map(s=>s.getBoundingClientRect().width/t.getBoundingClientRect().width))
          }))
          check(JSON.stringify(actual.groups)===JSON.stringify([row.before,row.requested,row.hits,row.misses,row.after]),'blocks')
          check(actual.bytes==='本步读 '+row.misses.length*trace.block_bytes+' 字节，累计 '+row.cumulative_bytes+' 字节。','bytes')
          const c=row.clocks[String(w)]
          check(actual.times[0]==='等待计算结束再读 · 等待 '+c.late_wait+' 格' && actual.times[1]==='提前发起读 · 等待 '+c.early_wait+' 格','waiting')
          for(const [j,wait] of [c.late_wait,c.early_wait].entries()){
            check(Math.abs(actual.bars[j][0]-w/15)<.005 && Math.abs(actual.bars[j][1]-wait/15)<.005,'time bars')
          }
          states++
        }
      }
    }
    await capacity.selectOption('2');await position.selectOption('0');await win.selectOption('4')
    check(await widget.getByRole('button',{name:'上一步'}).isDisabled(),'first step')
    const next=widget.getByRole('button',{name:'下一步'})
    await next.focus();await next.press('Enter');await next.press('Enter')
    check(await position.inputValue()==='2','keyboard step')
    await widget.screenshot({path:work+'/cache-'+width+'.png'})
    if(width===390){
      const [download]=await Promise.all([page.waitForEvent('download'),main.getByRole('link',{name:'历史块实验包',exact:true}).click()])
      check(!await download.failure() && download.suggestedFilename()==='lookahead-kv.zip','download')
      await download.saveAs(work+'/lookahead-kv.zip')
    }
    await main.getByRole('link',{name:'M4 实际怎样选块',exact:true}).click()
    await arrival('models/minimax-m4#two-layer-selection')
    widths.push({width,states})
  }
  check(!errors.length,JSON.stringify(errors))
  return {widths,code,errors}
}
