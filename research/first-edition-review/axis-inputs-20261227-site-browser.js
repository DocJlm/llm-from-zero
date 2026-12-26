async page => {
  const {base,folder,expected,widths} = __CONFIG__
  const visits=[],errors=[],pictures=[],favicon=[]
  const check=(ok,note)=>{ if(!ok) throw Error(JSON.stringify(note)) }
  for (const [width,font] of widths) {
    const touch=width<500
    const ctx=await page.context().browser().newContext({
      viewport:{width,height:940},colorScheme:font===22?'dark':'light',
      hasTouch:touch,reducedMotion:'reduce'
    })
    try {
      const p=await ctx.newPage()
      p.setDefaultTimeout(32000)
      p.on('pageerror',e=>errors.push(e.message.slice(0,140)))
      p.on('console',m=>{
        if(m.type()!=='error'&&!/hydration.*mismatch/i.test(m.text()))return
        if(m.location().url.endsWith('/favicon.ico')&&m.text().includes('404'))favicon.push(width)
        else errors.push(m.text().slice(0,180))
      })
      p.on('response',r=>{if(r.status()>=400)errors.push([r.status(),r.url().split('?')[0].slice(-96)])})
      await p.goto(base+'zh-cn/course/03-math-ml/numpy-shapes-axes-broadcasting')
      const link=p.getByRole('link',{name:'点一下小图的左上角',exact:true})
      await link.waitFor()
      const prefs=p.getByRole('button',{name:'阅读设置',exact:true})
      if(font===22) {
        await prefs.click()
        await p.getByRole('slider',{name:/字号/}).press('End')
        await prefs.click()
      }
      const target=base+'zh-cn/course/16-multimodal/image-inputs#flip-image-axis'
      check(await link.evaluate(el=>el.href)===target,'wrong lesson')
      await link.press('Enter')
      await p.waitForURL(target)
      const box=p.getByRole('region',{name:'用十二个像素核对水平翻转'})
      await box.waitFor()
      await p.waitForFunction(n=>getComputedStyle(document.querySelector('main .vp-doc p')).fontSize===n+'px',font)
      await p.evaluate(()=>document.fonts.ready.then(()=>true))
      await p.waitForTimeout(700)
      const top=await p.locator('#flip-image-axis').evaluate(el=>Math.round(el.getBoundingClientRect().top))
      check(top>=0&&top<650,['anchor',width,top])
      const pixels=box.locator('.pixels button')
      const alpha=box.getByRole('checkbox')
      const choose=async (btn,key='Enter')=>touch?await btn.tap():await btn.press(key)
      const result={width,font,touch,top,positions:0,maxOverflow:0,modes:[]}
      for(const [variant,c] of [['rgb',3],['rgba',4]]) {
        if(c===4)await choose(alpha,'Space')
        check(await alpha.isChecked()===(c===4),'alpha')
        for (const [name,mode] of [['一张彩色图','one'],['当成灰度批次','raw'],['补上批次轴','batch']]) {
          const opt=box.getByRole('button',{name,exact:true})
          await choose(opt)
          check(await opt.getAttribute('aria-pressed')==='true','input')
          check(await box.locator('.choices [aria-pressed=true]').count()===1,'selection')
          const raw=mode==='raw'
          const letters=(c===4?'RGBA':'RGB').split('')
          if(raw)letters.reverse()
          const entry=await box.locator('.input-line').innerText()
          check(entry.includes(mode==='batch'?'NHWC [1, 3, 4, '+c+']':(raw?'NHW':'HWC')+' [3, 4, '+c+']'),entry)
          const note=await box.locator('.note').innerText()
          if(raw)check(note.includes(c===4?'没有形状警告':'触发了形状警告'),note)
          await choose(pixels.first())
          if((raw&&c===4)||(!raw&&mode==='one'&&c===3)) {
            const file=variant+'-'+width+'.png'
            // Capture the entire exercise with room for the pinned course navigation.
            await p.setViewportSize({width,height:2100})
            await box.evaluate(el=>el.scrollIntoView({behavior:'instant',block:'center'}))
            await p.waitForTimeout(120)
            const start=(await box.boundingBox()).y
            check(start>90,['heading',start,width])
            await box.screenshot({path:folder+'/'+file,animations:'disabled'})
            await p.setViewportSize({width,height:940})
            pictures.push({file,width})
          }
          for(let i=0;i<12;i++){
            const item=pixels.nth(i)
            if(i)await choose(item,i%2?'Space':'Enter')
            const row=await box.evaluate(el=>{
              const get=t=>el.querySelector(t)
              const overflow=Math.max(document.documentElement.scrollWidth-innerWidth,
                ...[el,...el.querySelectorAll('button,.numbers,.workspace,.note,.input-line,.where,.intro')]
                  .map(v=>v.scrollWidth-v.clientWidth))
              return {overflow,id:get('.verdict b').innerText,
                source:get('.source-values').innerText,
                marks:[...el.querySelectorAll('.numbers small')].map(v=>v.innerText),
                nums:[...el.querySelectorAll('.numbers b')].map(v=>Number(v.innerText)),
                selected:[...el.querySelectorAll('.pixels button')].map((b,j)=>b.getAttribute('aria-pressed')==='true'?j:-1).filter(j=>j!==-1)}
            })
            const y=Math.floor(i/4),x=i%4
            const values=expected[variant][mode][y][x]
            check(row.id==='#'+(y*4+(raw?x:3-x)+1)&&row.selected.join()===String(i),[width,i,row])
            const source=expected[variant].one[y][raw?3-x:x]
            check(row.source==='['+source.join(', ')+']',[width,i,row.source])
            check(row.nums.join()===values.join()&&row.marks.join()===letters.join(),[width,i,row,values])
            check(row.overflow<=1,[width,mode,i,row.overflow])
            result.positions++
            result.maxOverflow=Math.max(result.maxOverflow,row.overflow)
          }
          result.modes.push(variant+'-'+mode)
        }
      }
      visits.push(result)
    } finally {await ctx.close()}
  }
  return {visits,pictures,errors,favicon}
}
