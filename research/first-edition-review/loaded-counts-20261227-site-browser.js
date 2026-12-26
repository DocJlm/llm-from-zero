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
      const command=root+'course/02-computer-python/command-line-and-config#twice-rate'
      const lab=root+'labs/practice-audit#two-thresholds'
      const batch=root+'course/04-neural-networks/data-and-batches#which-three'
      const parallel=root+'course/12-training-systems/data-parallel-training#count-presentations'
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
      const shot=async key=>{
        const file=key+'-'+width+'.png'
        await p.screenshot({path:folder+'/'+file,animations:'disabled'})
        pictures.push({file,width})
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
        info.states.push({name:phrase,spill:result.overflow})
      }
      const table=async (name,key,rows)=>{
        const block=main.locator('table').filter({hasText:key})
        check(await block.count()===1,[width,key])
        check(await block.locator('tbody tr').count()===rows,[name,rows])
        await block.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
        await p.waitForTimeout(380)
        const state=await block.evaluate(el=>{
          let item=el
          const container=el.closest('main')
          while(item&&item!==container){
            if(item.scrollWidth>item.clientWidth+1&&['auto','scroll'].includes(getComputedStyle(item).overflowX)){
              const start=item.scrollLeft
              item.scrollLeft=item.scrollWidth
              const delta=item.scrollLeft-start
              item.scrollLeft=0
              return {delta,overflow:document.documentElement.scrollWidth-innerWidth,wide:true}
            }
            item=item.parentElement
          }
          const box=el.getBoundingClientRect()
          return {wide:false,overflow:Math.max(box.right-innerWidth,-box.left)}
        })
        check(state.overflow<=1&&(!state.wide||state.delta>0),state)
        info[name]=state
      }
      await p.goto(root+'course/02-computer-python/command-line-and-config')
      const prefs=p.getByRole('button',{name:'阅读设置',exact:true})
      await prefs.waitFor()
      if(font===22){
        await prefs.click()
        await p.getByRole('slider',{name:/字号/}).press('End')
        await prefs.click()
      }
      await open(command)
      const icon=await p.evaluate(async()=>{
        const tag=document.querySelector('link[rel="icon"][type="image/svg+xml"]')
        const res=await fetch(tag.href)
        const bytes=await res.arrayBuffer()
        const h=await crypto.subtle.digest('SHA-256',bytes)
        return {path:new URL(tag.href).pathname,status:res.status,mime:res.headers.get('Content-Type'),
          sha256:Array.from(new Uint8Array(h),n=>n.toString(16).padStart(2,'0')).join('')}
      })
      check(icon.status===200&&icon.path==='/llm-from-zero/favicon.svg'&&icon.mime.includes('svg'),icon)
      info.icon=icon.sha256
      const demo=main.locator('pre').filter({hasText:'options_demo.py --target-rate 0.9 --target-rate 0.5'})
      check(await demo.count()===1,'missing repeated option')
      await follow('练习记录检查器里互换两个门槛',lab)
      await answer('第一个值写错也无所谓吗','xyz')
      await table('labTable','summary.met_count',4)
      await shot('rate')
      await follow('选项为什么会被覆盖',command)
      await open(batch)
      const code=main.locator('pre').filter({hasText:'for order in ([0, 1, 2, 3]'})
      check(await code.count()===1&&(await code.innerText()).includes('error_sum / len(data)'), 'loader block')
      await answer('能抵消错用分母的影响吗','0.5625')
      await table('singleTable','没收到的记录',2)
      await shot('loader')
      await follow('采样器与加载器分别丢掉了谁',parallel)
      await table('doubleTable','按六次实际读取统计',3)
      await follow('第四编的四条记录',batch)
      await p.goto(root+'models/qwen-hybrid-state#same-label')
      const chart=p.getByRole('region',{name:'对照三个 35B-A3B 检查点'})
      await chart.waitFor()
      await press(chart.getByRole('button',{name:'只看查找表'}))
      await p.waitForTimeout(450)
      const rgb=await chart.evaluate(el=>{
        const color=key=>getComputedStyle(el.querySelector(key)).color
        return [color('.modes [aria-pressed="true"]'),color('.result b')]
      })
      const expected=font===22?['rgb(118, 201, 237)','rgb(255, 174, 112)']:['rgb(20, 102, 141)','rgb(184, 83, 25)']
      check(rgb.join()===expected.join(),[rgb,expected])
      check((await chart.innerText()).includes('98.1%'),'ngram')
      info.palette=rgb
      visits.push(info)
    }finally{await ctx.close()}
  }
  return {visits,errors,pictures}
}
