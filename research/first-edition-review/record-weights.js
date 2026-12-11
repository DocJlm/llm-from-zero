async page => {
  const {root, work, samples, probes, titles, tiny, sizes, urls} = __CONFIG__
  const totals=[]
  const errors=[], checks=[], hits=[], questions=[], links=[], downloads=[]
  page.on('pageerror', e=>errors.push(e.message))
  page.on('console', msg=>{if (msg.type()==='error'||/hydration.*mismatch/i.test(msg.text()))errors.push(msg.text())})
  const expect=(flag,why)=>{if(!flag) throw Error(JSON.stringify(why))}
  const main=page.locator('main .vp-doc')
  const strings=async (locator, expected)=>{
    const actual=(await locator.allTextContents()).map(s=>s.trim())
    expect(JSON.stringify(actual)===JSON.stringify(expected),{actual,expected})
  }
  const value=s=>{
    const [a,b=1]=s.split('/').map(Number)
    return a/b
  }
  const answers=[['全表','65','休息前后'],['33','低分组','每组的分量'],
    ['覆盖框','1601','DETAIL','历史资料','操作身份冲突','尚未确认支持']]
  async function go(slug) {
    await page.goto(root+slug)
    await page.waitForFunction(()=>document.querySelector('#app')?.__vue_app__)
    await page.evaluate(()=>document.fonts.ready.then(()=>true))
  }
  for(const width of [320,390,1280]) {
    await page.setViewportSize({width,height:920})
    await page.emulateMedia({reducedMotion:'reduce',colorScheme:width===320?'dark':'light'})
    const layout=async (box)=>{
      const result=await box.evaluate((box,w)=>{
        const html=document.documentElement
        const failures=[]
        for (const n of [16,19,22]){
          html.style.setProperty('--ev-doc-font-size',n+'px')
          if(html.scrollWidth!==w)failures.push(['page',n,html.scrollWidth,w])
          for(const el of [box,...box.querySelectorAll('button,label,.marks,.piece,.sum,.sum>div,.grading,.choices,.rates,.rates article,summary')]){
            if(el.scrollWidth>el.clientWidth+1)failures.push([el.className,n,el.scrollWidth,el.clientWidth])
          }
        }
        html.style.removeProperty('--ev-doc-font-size')
        return failures
      },width)
      expect(!result.length,[width,result])
    }
    for(const [i,[query,target]] of probes.entries()){
      const slug=target.split('#')[0]
      await go(slug)
      const box=main.locator(['[data-ledger=split]','[data-ledger=missing]','.en-lab[data-mode=denominator]'][i])
      await box.waitFor()
      const presets=box.locator('.choices button')
      const inputs=box.locator('input')
      const sums=box.locator('.sum strong')
      const states=[]
      if(i===0) {
        await strings(sums,['28 / 40','3 / 5','68%'])
        await inputs.last().press('ArrowRight')
        await strings(sums,['28 / 40','2 / 5','68%'])
        let row=-1
        for(const [i,k,x,y,m,met,avg] of samples.splits){
          if(width!==390&&![1,5,9,14].includes(k))continue
          if(i!==row){await presets.nth(i).press('Space');row=i}
          if(+await inputs.first().inputValue()!==k)await inputs.first().fill(String(k))
          if(+await inputs.last().inputValue()!==x)await inputs.last().fill(String(x))
          await strings(box.locator('.piece strong'),[x+' / '+k,y+' / '+m])
          await strings(box.locator('.piece .status'),[x*5>=k*4?'达标':'未达标',y*5>=m*4?'达标':'未达标'])
          await strings(sums,['28 / 40',met+' / 5',Number((100*value(avg)).toFixed(3))+'%'])
          await layout(box)
          states.push([i,k,x])
        }
        await box.locator('button.reset').press('Enter')
        await strings(sums,['28 / 40','3 / 5','68%'])
      } else if(i===1) {
        const cells=box.locator('.grading button')
        const checkMean=(m,n)=>m===null?'无定义':Math.round(n*value(m))+' ÷ '+n+' = '+Number(value(m).toFixed(3))
        for (const j of [1,2,3,0]){
          await presets.nth(j).press('Enter')
          const mask=[63,59,51,0][j]
          const [,n,k,a,b]=samples.masks[mask]
          await strings(sums,[checkMean(a,n),checkMean(b,k)])
        }
        for (const [bits,n,k,a,b] of samples.masks){
          if(width!==390&&!['000000','111011','111111','110011','010101','010000'].includes(bits))continue
          for (let j=0;j<6;j++){
            const cell=cells.nth(j)
            if((await cell.getAttribute('aria-pressed')==='true')!==(bits[j]==='1'))await cell.press('Space')
          }
          await strings(sums,[checkMean(a,n),checkMean(b,k)])
          await strings(box.locator('.caption'),['可见 '+n+' / 6 次评分，覆盖 '+k+' / 3 个提示。'])
          await layout(box)
          states.push(bits)
        }
        await presets.nth(2).click()
      } else {
        for(const a of [[12,9,8,6],[12,9,8,7],[12,9,8,8],[12,9,8,9],[12,0,0,0],[0,0,0,0],[12,9,8,7]]){
          for(let j=0;j<4;j++)await inputs.nth(j).fill(String(a[j]))
          const [n,r,l,s]=a
          if(s>l){
            expect(!(await box.locator('.rates').count())&&(await box.innerText()).includes('应满足'),a)
          }else{
            const pairs=[[r,n],[l,r],[s,r],[s,n]]
            await strings(box.locator('.rates strong'),pairs.map(([x,y])=>x+' / '+y))
            await strings(box.locator('.rates span'),pairs.map(([x,y])=>y?(x/y*100).toFixed(2)+'%':'未定义'))
          }
          await layout(box)
          states.push(a)
        }
      }
      checks.push({slug,width,states})
      await page.setViewportSize({width,height:1800})
      await box.evaluate(e=>window.scrollBy({top:e.getBoundingClientRect().top-110,behavior:'instant'}))
      await box.screenshot({path:work+'/'+i+'-'+width+'.png'})
      await page.setViewportSize({width,height:920})
      if(i<2){
        const file=['first-four-labs.zip','tinystories-audit-v2.zip'][i]
        const link=main.locator('a[href$="/'+file+'"]')
        const href=await link.getAttribute('href')
        expect(href.startsWith('/llm-from-zero/labs/'),href)
        links.push([width,file,href])
        if(width===390){
          const [d]=await Promise.all([page.waitForEvent('download'),link.click()])
          expect(!await d.failure()&&d.suggestedFilename()===file,file)
          await d.saveAs(work+'/'+file)
          downloads.push(file)
        }
      }
      const qs=main.locator('details.check-question')
      expect(await qs.count()===titles[i].length,slug)
      for(const [j,t] of titles[i].entries()){
        const panel=qs.nth(j),summary=panel.locator('summary')
        expect(!(await panel.evaluate(e=>e.open))&&(await summary.innerText()).includes(t),t)
        await summary.press('Enter')
        expect(await panel.evaluate(e=>e.open)&&(await panel.innerText()).includes(answers[i][j]),[t,await panel.innerText()])
        await layout(panel)
        await summary.press('Space')
        expect(!await panel.evaluate(e=>e.open),t)
        questions.push([width,t])
      }
      await go('')
      await page.getByRole('button',{name:'搜索教程'}).click()
      const search=page.locator('.VPLocalSearchBox')
      await search.locator('input[type=search]').fill(query)
      const hit=search.locator('a.result').first()
      await hit.focus()
      await hit.press('Enter')
      await page.waitForURL(root+target)
      await main.locator('#'+target.split('#')[1]).waitFor()
      hits.push([width,query,target])
    }
    await go('')
    await page.getByRole('button',{name:'搜索教程'}).click()
    const search=page.locator('.VPLocalSearchBox')
    await search.locator('input[type=search]').fill(tiny[0])
    await search.locator('a.result').first().press('Enter')
    await page.waitForURL(root+tiny[1])
    await main.locator('#mask-storage').waitFor()
    hits.push([width,...tiny])
    const anchorSet=await main.locator('a').evaluateAll(nodes=>nodes.map(n=>n.href))
    for(const url of urls)expect(anchorSet.includes(url),url)
    const table=await main.locator('table').allTextContents()
    expect(table.some(t=>['14,983,936','33,554,432','15,859','24,554','48,578,813'].every(n=>t.includes(n))),table)
    expect(table.some(t=>t.includes('268,822,634')&&t.includes('323,394,263')),table)
    const calc=main.locator('[data-tinystories-mode=parameters]')
    const choice=calc.locator('select')
    const names=await choice.first().locator('option').allTextContents()
    expect(names.length===7,names)
    for (const [idx,label] of names.entries()){
      const id=label.replace('TinyStories-','')
      await choice.first().selectOption(String(idx))
      for(const [j,mode] of ['published','teaching'].entries()){
        await choice.last().selectOption(mode)
        const n=Number((await calc.locator('[data-value=parameters]').innerText()).replaceAll(',',''))
        expect(n===sizes[id][j],[id,j,n,sizes[id]])
        totals.push([width,id,mode,n])
      }
    }
    await layout(calc)
  }
  expect(!errors.length,errors)
  return {errors,checks,hits,questions,links,downloads,totals}
}
