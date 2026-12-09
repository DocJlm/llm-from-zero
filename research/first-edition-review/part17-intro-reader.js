async page=>{
  const config=__CONFIG__
  const {root,width,shots,work,downloads}=config
  const errors=[],tables=[],files=[],sensitivity=[],traces=[],images=[],pages=[]
  page.on('pageerror',e=>errors.push(String(e)))
  const eq=(a,b,n)=>{if(JSON.stringify(a)!==JSON.stringify(b))throw Error(n+' '+JSON.stringify([a,b]))}
  const course=root+'/course/17-independent-research/'
  const size=height=>page.setViewportSize({width,height})
  await size(900)
  const fit=async()=>{
    const scroll=await page.evaluate(()=>document.documentElement.scrollWidth)
    if(scroll>width)throw Error(page.url()+' horizontal scroll '+scroll)
  }
  const open=async(url,selector)=>{
    await page.goto(url,{waitUntil:'load'})
    await page.locator(selector).first().waitFor()
    await page.evaluate(()=>document.fonts.ready.then(()=>true))
    await fit()
    pages.push(new URL(page.url()).pathname)
    return page.locator(selector)
  }
  const shot=async(box,label)=>{
    const name=label+'-'+width+'.png'
    await size(1900)
    await box.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
    await box.screenshot({path:shots+'/'+name,animations:'disabled'})
    await size(900)
    images.push(name)
  }
  const guide=async(i,hash)=>{
    const [slug,...paths]=downloads[i]
    const url=root+'/labs/'+slug+hash
    if(hash){
      await page.locator('a[href$="/labs/'+slug+hash+'"]').first().click()
      await page.waitForURL(url)
      await page.locator(hash).waitFor()
      await fit()
      pages.push(new URL(page.url()).pathname)
    }else await open(url,'a[href$=".zip"]')
    for(const file of paths){
      const name=file.split('/').at(-1)
      const link=page.locator('a[href$="/'+name+'"]').first()
      const [dl]=await Promise.all([page.waitForEvent('download'),link.click()])
      eq(dl.suggestedFilename(),name,'zip')
      await dl.saveAs(work+'/'+name)
      files.push(file)
    }
  }
  const choose=async(box,...fields)=>{
    for(let i=0;i<fields.length;i++)await box.locator('select').nth(i).selectOption(fields[i])
  }
  const record=async box=>JSON.parse(await box.locator('details pre').textContent()).result
  const values=(box,query)=>box.locator(query).allTextContents()
  const edit=await open(course+'formulating-research-questions#weight-reversal','.reversal')
  const field=edit.locator('.body button')
  const capture=async(a,b)=>{
    const state=await edit.evaluate(el=>{
      const texts=q=>Array.from(el.querySelectorAll(q),e=>e.textContent.trim())
      return {pair:el.dataset.pair,scores:texts('.scores strong'),parents:texts('.parent strong'),
        deltas:texts('.delta'),bits:texts('.bits span'),buttons:Array.from(el.querySelectorAll('.body button'),
          e=>[e.textContent.trim(),e.getAttribute('aria-pressed')])}
    })
    eq(state.pair,a+'|'+b,'edited pair')
    tables.push(state)
  }
  const a='11000000',b='00001110',empty='00000000'
  const click=label=>edit.getByRole('button',{name:label,exact:true}).click()
  await capture(a,b)
  await field.nth(15).focus()
  await page.keyboard.press('Enter')
  await capture(a,'00001111')
  await click('复位')
  await shot(edit,'averages')
  await click('交换 A 和 B')
  await capture(b,a)
  await click('全部置零')
  await capture(empty,empty)
  for(let k=0;k<16;k++){
    const key=field.nth(k)
    const bit=empty.slice(0,k>>1)+'1'+empty.slice((k>>1)+1)
    await key.click()
    await capture(k%2?empty:bit,k%2?bit:empty)
    await key.click()
    await capture(empty,empty)
  }
  await click('复位')
  await capture(a,b)
  for(const [name,options] of Object.entries({weights:{parent:'1/3',question:'3/8'},states:{not_run:'3/8 至 1/2',success:'1/2',failure:'3/8',timeout:'3/8'}})){
    const lab=page.locator('[data-research-mode='+name+']')
    for(const [value,want] of Object.entries(options)){
      await choose(lab,value)
      eq(await lab.locator('.rq-result strong').textContent(),want,value)
    }
  }
  await fit()
  await guide(0,'#weight-reader')
  const formula=await open(course+'reading-research-evidence#tilted-bases','[data-evidence-mode=formula]')
  const rates=page.locator('[data-evidence-mode=rates]')
  for(const [basis,pct] of [['time','24.59%'],['throughput','32.62%']]){
    await choose(rates,basis)
    eq(await rates.locator('.re-result strong').textContent(),pct,basis)
  }
  for(const {p,relation,result:r} of config.directions){
    await choose(formula,String(p),relation)
    eq(await values(formula,'.re-comparison strong'),[r.from_definition,r.derived_expression,r.printed_expression],relation)
    if(p===2&&relation==='tilted')await shot(formula,'tilted')
    await fit()
  }
  await guide(1,'')
  const box=await open(course+'reproducing-a-specific-claim#null-direction','[data-replication-mode=sensitivity]')
  for(const input of ['original','challenge'])for(const adapter of ['zero','nonzero'])for(const ref of ['missing','declared','double']){
    await choose(box,input,adapter,ref)
    const result=await record(box)
    eq(await box.locator('.rt-verdict strong').textContent(),result.passed_coordinates+' / 6','pass total')
    const rows=await values(box,'.rt-inputs strong')
    sensitivity.push({input,adapter,ref,rows,result})
    if(input==='challenge'&&adapter==='nonzero'&&ref==='missing'){
      await shot(box,'directions')
      const detail=box.locator('.rt-scroll')
      await detail.focus()
      await page.keyboard.press('ArrowRight')
      await page.waitForFunction(()=>document.querySelector('.rt-scroll').scrollLeft>0)
      const visible=await detail.evaluate(el=>{
        el.scrollLeft=el.scrollWidth
        const edge=el.getBoundingClientRect()
        return [...el.querySelectorAll('tbody tr td:last-child')].map(td=>{
          const c=td.getBoundingClientRect()
          return c.left>=edge.left-1&&c.right<=edge.right+1?td.textContent:'outside'
        })
      })
      eq(visible,['是','是','是','是','否','否'],'rightmost column')
      await shot(detail,'comparison')
      await detail.evaluate(el=>{el.scrollLeft=0})
    }
    await fit()
  }
  await box.locator('footer button').click()
  eq(await box.locator('select').evaluateAll(e=>e.map(f=>f.value)),['original','zero','missing'],'reset')
  const trace=page.locator('[data-replication-mode=trace]')
  for(const dtype of ['float64','float32'])for(const allow of ['yes','no'])for(const storage of ['standard','transposed']){
    await choose(trace,dtype,allow,storage)
    for(let n=0;n<5;n++){
      const button=trace.locator('.rt-steps button').nth(n)
      await button.click()
      eq(await button.getAttribute('aria-pressed'),'true','step')
      traces.push({dtype,allow,storage,n,current:(await record(trace)).current})
    }
  }
  await fit()
  await guide(2,'#direction-reader')
  return {errors,files,pages,images,tables,sensitivity,traces}
}
