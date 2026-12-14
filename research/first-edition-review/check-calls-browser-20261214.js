async page => {
  const {base,work,source} = __CONFIG__
  const errors=[], visits=[]
  const need=(ok,what)=>{ if(!ok) throw Error(JSON.stringify(what)) }
  page.on('pageerror',e=>errors.push(e.message.slice(0,160)))
  page.on('console',m=>{
    if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text().slice(0,180))
  })
  page.on('response',r=>{ if(r.status()>=400)errors.push([r.status(),r.url()]) })
  const main=page.locator('main')
  const course=base+'zh-cn/course/'
  const first='missing-test-call', second='_6-代码分数从哪些测试来'
  const one=course+'02-computer-python/exceptions-and-debugging#'+first
  const two=course+'14-evaluation-reliability/scoring-text-and-code#'+second
  async function arrived(url){
    await page.waitForURL(u=>decodeURI(u.href)===url,{timeout:16000})
    await page.waitForFunction(()=>!!document.querySelector('#app')?.__vue_app__)
    await page.evaluate(()=>document.fonts.ready.then(()=>true))
    const id=url.split('#')[1]
    await page.waitForFunction(id=>{
      const y=document.getElementById(id)?.getBoundingClientRect().top
      return y>=20 && y<innerHeight-35
    },id,{timeout:12000})
    const state=await main.evaluate((el,id)=>{
      const root=document.documentElement
      const head=document.getElementById(id)
      return {id,title:head.innerText.trim(),y:Math.round(head.getBoundingClientRect().top),
              overflow:root.scrollWidth-root.clientWidth,mathErrors:el.querySelectorAll('.katex-error').length}
    },id)
    need(state.overflow<=1 && !state.mathErrors,state)
    return state
  }
  async function answer(text,fragments,file){
    const item=main.locator('details.check-question').filter({has:page.locator('summary',{hasText:text})})
    await item.waitFor()
    need(await item.count()===1 && !await item.evaluate(el=>el.open),text)
    const summary=item.locator('summary')
    await summary.click()
    await item.locator('p').first().waitFor({state:'visible'})
    const contents=await item.innerText()
    need(fragments.every(s=>contents.includes(s)),contents)
    const layout=await item.evaluate(el=>{
      const {left,right}=el.getBoundingClientRect()
      return {fits:left>=-1 && right<=innerWidth+1 && document.documentElement.scrollWidth<=innerWidth+1,
              lines:[...el.querySelectorAll('p')].map(p=>p.scrollWidth-p.clientWidth)}
    })
    need(layout.fits && layout.lines.every(n=>n<=1),[text,layout])
    const measure=async end=>{
      const pos=await item.evaluate((el,end)=>{
        const r=el.getBoundingClientRect()
        window.scrollBy({top:end?r.bottom-innerHeight+32:r.top-143,behavior:'instant'})
        const a=el.getBoundingClientRect()
        return {top:Math.round(a.top),bottom:Math.round(a.bottom),height:innerHeight}
      },end)
      const target=end?item.locator('p').last():summary
      need(await target.evaluate(el=>{
        const r=el.getBoundingClientRect()
        return el.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2))
      }),'covered '+text)
      return pos
    }
    layout.first=await measure(false)
    if(layout.first.bottom>layout.first.height){
      await page.screenshot({path:work+'/top-'+file,animations:'disabled'})
      layout.last=await measure(true)
      need(layout.last.bottom<=layout.last.height && layout.first.top-layout.last.top<layout.first.height-143,'gap')
      await page.screenshot({path:work+'/end-'+file,animations:'disabled'})
    }else{
      await item.screenshot({path:work+'/'+file,animations:'disabled'})
    }
    await summary.press('Enter')
    need(!await item.evaluate(el=>el.open),'toggle '+text)
    return layout
  }
  async function follow(title,to){
    const a=main.getByRole('link',{name:title,exact:true})
    await a.waitFor()
    need(decodeURI(await a.evaluate(el=>el.href))===to,title)
    await a.click()
    return await arrived(to)
  }
  for(const width of [320,1280]){
    await page.setViewportSize({width,height:900})
    await page.emulateMedia({colorScheme:width===320?'dark':'light',reducedMotion:'reduce'})
    await page.goto('about:blank')
    const response=await page.goto(one,{waitUntil:'domcontentloaded'})
    need(response.ok(),response.status())
    const start=await arrived(one)
    const dark=await page.evaluate(()=>document.documentElement.classList.contains('dark'))
    const block=main.locator('pre code').filter({hasText:'def check_extra():'})
    need(await block.count()===1,'one exercise')
    need((await block.textContent()).trim()===source,'code differs')
    const part2=await answer('让第二条断言真的跑一次',
      ['AssertionError: 第五题没地方放','return (count + 3) // 4','0 题和 8 题'],'answer-206-'+width+'.png')
    const forward=await follow('给模型写出的代码打分',two)
    const part14=await answer('先数实际运行的记录',
      ['一共 4 行','一共 16 行','20 行','100 个判断','C01 到 C03','把 C04 从第二版的清单里删掉'],'answer-1403-'+width+'.png')
    const back=await follow('第 206 节的调用检查',one)
    need((await block.textContent()).trim()===source,'return code')
    visits.push({width,dark,start,forward,back,part2,part14})
  }
  return {visits,errors}
}
