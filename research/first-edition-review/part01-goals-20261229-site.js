async page => {
  const { base, folder, slugs, tokens } = __CONFIG__
  const errors = [], visits = [], checks = [], screens = []
  const expect = (ok, value) => { if (!ok) throw Error(JSON.stringify(value).slice(0, 500)) }
  for (const width of [320,1280]) {
    const touch = width === 320
    const context = await page.context().browser().newContext({
      viewport: {width,height:touch?760:960}, hasTouch:touch, reducedMotion:'reduce', locale:'zh-CN'
    })
    try {
      const p = await context.newPage()
      p.setDefaultTimeout(8500)
      p.on('pageerror',e => errors.push(e.message.slice(0,150)))
      p.on('console',m => {if(m.type()==='error'||/hydration.*mismatch/i.test(m.text())) errors.push(m.text().slice(0,150))})
      p.on('response',r => {if (r.status() >= 400) errors.push([r.status(),r.url().slice(base.length)])})
      p.on('request',r => {if (/^https?:/.test(r.url()) && !r.url().startsWith(base)) errors.push('external')})
      const press = async el => {
        await el.evaluate(x=>x.scrollIntoView({block:'center',behavior:'instant'}))
        if (touch) await el.tap()
        else await el.press('Enter')
      }
      const push = (el,name) => press(el.getByRole('button',{name,exact:true}))
      const numbers = async locator => (await locator.allTextContents()).map(Number)
      const match = (a,b) => expect(JSON.stringify(a)===JSON.stringify(b),[a,b])
      for (const [key,slug] of Object.entries(slugs)) {
        const chapter=Number(key)
        expect((await p.goto(base+slug,{waitUntil:'networkidle'})).ok(),slug)
        await p.evaluate(()=>document.fonts.ready)
        const main = p.locator('main')
        await main.locator('h1').first().waitFor()
        if(chapter===101) {
          const box=main.locator('.parameter-lab')
          for(let i=0;i<4;i++) await push(box,'训练一步')
          await box.locator('input[type=number]').fill('5')
          match(await numbers(box.locator('.metrics strong')),[4,1.875,.0390625])
          match(await numbers(box.locator('output strong')),[9.375])
          await box.locator('select').nth(1).selectOption('0.5')
          match(await numbers(box.locator('.metrics strong')),[0,0,10])
          await push(box,'训练一步')
          match(await numbers(box.locator('.metrics strong')),[1,5,22.5])
          await press(main.locator('#third-box ~ details').first().locator('summary'))
          await main.getByText('工具执行记录',{exact:true}).first().waitFor()
          await main.locator('img[src*="training-and-inference"]').evaluate(x=>x.decode())
        }
        if(chapter===102) {
          const real = main.locator('input[value=real]')
          await real.check()
          for(const [i,row] of tokens.entries()) {
            await main.locator('#token-sample').selectOption(String(i))
            match((await main.locator('.token-count').innerText()).match(/\d+(?= 个)/g).map(Number),[row.codepointCount,row.byteCount,row.ids.length])
            match((await main.locator('.token-pieces small').allTextContents()).map(s=>Number(s.split(' ').at(-1))),row.ids)
          }
        }
        if(chapter===104) {
          const box=main.locator('.handbook')
          for (const [order,limit,used] of [['v1 在前',50,38],['v2 在前',50,46],['v2 在前',56,56],['漏掉 v2',70,38]]) {
            await push(box,order)
            await push(box,String(limit))
            match((await box.locator('.total strong').innerText()).match(/\d+/g).map(Number),[used,limit])
          }
        }
        if(chapter===105) {
          const box=main.locator('.request-walkthrough')
          for(const [value,result,answer] of [['current','handbook-v2','周五'],['old','handbook-v1','不能据此'],['denied','未返回任何','无法读取'],['missing','0 条匹配','不足以确定']]) {
            await box.locator('select').selectOption(value)
            const trace=box.locator('.trace')
            for(const part of ['lookup-01',value==='denied'?'没有执行':value==='old'?'找到旧版':'执行检索',result,answer]) {
              await push(box,'下一步')
              const msg=await trace.innerText()
              expect(msg.includes(part),[value,part,msg])
            }
          }
        }
        if(chapter===108) {
          const box=main.locator('.compare-rates')
          for(let i=0;i<4;i++) await push(box,'下一步')
          const values=await numbers(box.locator('.values strong'))
          match(values.slice(0,8),[.1,1.875,.0390625,5.625,.2,2,0,6])
          match(values.at(-1),-24.375)
        }
        const details={102:'逐步核对两边',103:'核对规则究竟',104:'按三次工作安排',105:'沿着 lookup-01',106:'把重复出现',107:'从两种错误',108:'对照三条'}
        if(details[chapter]) {
          const summary=main.locator('summary').filter({hasText:details[chapter]})
          await press(summary)
          expect(await summary.evaluate(el=>el.parentElement.open),chapter)
        }
        for(const px of [17,22]) {
          await p.evaluate(n=>{
            document.documentElement.style.setProperty('--ev-doc-font-size',n+'px')
            document.documentElement.classList.toggle('dark',n===22)
          },px)
          if(chapter===102) {
            const box=main.locator('.prefix-lab')
            const read = async (origin,out) => {
              const status=box.getByRole('status')
              match(await status.locator('em').allTextContents(),[origin,out])
              const message=await status.innerText()
              expect(message.includes(origin===out?'碰巧一样':'分开了'),message)
              expect(message.includes('结束标记')===(out==='。'),message)
              const [font,overflow,size]=await box.evaluate(el=>[
                parseFloat(getComputedStyle(el).fontSize),
                Math.max(...[el,...el.querySelectorAll('button,.paths,.result,.why')].map(e=>e.scrollWidth-e.clientWidth)),
                Math.min(...[...el.querySelectorAll('button,input')].map(e=>e.offsetHeight))
              ])
              expect(overflow<=1 && size>=44,[width,px,overflow,size])
              checks.push([width,px,origin,out,font,overflow,size])
            }
            await push(box,'我在学Python。')
            await push(box,'按签号选')
            await push(box,'55 号')
            await read('Python','Python')
            if(touch) await push(box,'56 号')
            else await box.getByRole('slider').press('ArrowRight')
            await read('Python','数学')
            const name='prefix-'+width+'-'+px+'.png'
            const original=p.viewportSize()
            try {
              await p.setViewportSize({...original,height:Math.max(original.height,Math.ceil((await box.boundingBox()).height)+240)})
              await box.evaluate(x=>x.scrollIntoView({block:'center',behavior:'instant'}))
              await box.screenshot({path:folder+'/'+name})
            } finally { await p.setViewportSize(original) }
            screens.push(name)
            await push(box,'我在学数学。')
            await read('数学','数学')
            await push(box,'贪心选择')
            await read('数学','Python')
            match(await box.getByRole('slider').count(),0)
            await push(box,'按签号选')
            await push(box,'86 号')
            await read('数学','英语')
            await push(box,'96 号')
            await read('数学','。')
          }
          const overflow=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
          expect(overflow<=1,[width,chapter,px,overflow])
          visits.push([width,chapter,px,overflow])
        }
      }
    } finally { await context.close() }
  }
  return {errors,visits,checks,screens}
}
