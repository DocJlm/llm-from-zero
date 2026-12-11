async page => {
  const {base,work,view,letters}=__CONFIG__
  const main=page.locator('main .vp-doc')
  const model='models/gpt5-routing', paper='papers/gpt4-scaling', voice='models/gpt4-to-omni', lab='labs/answer-routing'
  const routes=[
    ['course/07-first-training/reading-training-results','第 64 步的预测练习',paper,'predict-before-reveal'],
    ['course/09-modern-architectures/scaling-laws','先预测再揭开的五次 CPU 训练',paper,'predict-before-reveal'],
    ['course/16-multimodal/audio-inputs','三段长度相同的提示音',voice,'hear-time'],
    [model,'两份真实预测补回另外 196 格',lab,'covered-outcomes'],
    [lab,'十道题的换路练习',model,'swap-two']
  ]
  const errors=[],returns=[],forecasts=[],clips=[],downloads=[],layouts=[],questions=[]
  let swaps=[]
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  function check(value,why) { if(!value)throw Error(JSON.stringify(why)) }
  async function visit(slug){
    await page.goto(base+slug)
    await page.waitForFunction(()=>Boolean(document.querySelector('#app')?.__vue_app__))
  }
  async function openAnswers(slug,count){
    const list=main.locator('details.check-question')
    check(await list.count()===count,slug+' summaries')
    for(let i=0;i<count;i++){
      const block=list.nth(i), btn=block.locator('summary')
      await btn.focus()
      await btn.press('Enter')
      check(await block.evaluate(e=>e.open&&e.textContent.length>60&&document.documentElement.scrollWidth<=innerWidth),
            slug+' open '+i)
      await btn.press('Space')
      check(!(await block.evaluate(e=>e.open)),slug+' close '+i)
    }
    questions.push([slug,count])
  }
  async function take(slug){
    const link=main.getByRole('link',{name:'三项练习的复算包',exact:true})
    const [dl]=await Promise.all([page.waitForEvent('download'),link.click()])
    check(!await dl.failure()&&dl.suggestedFilename()==='study-controls.zip',slug+' download')
    await dl.saveAs(work+'/'+(downloads.length===0?'study-controls':slug.split('/')[1])+'.zip')
    downloads.push(slug)
  }
  async function layout(region,name,width){
    for(const size of [16,19,22]){
      const result=await region.evaluate((node,size)=>{
        document.documentElement.style.setProperty('--ev-doc-font-size',size+'px')
        const bounds=node.getBoundingClientRect()
        function outside(el) {
          // Axis labels and the end marker deliberately sit in the plot margins.
          if(el.classList.contains('plot')){
            if(getComputedStyle(el).overflowX!=='visible')return true
            return [...el.children].some(item=>{
              const r=item.getBoundingClientRect()
              return r.left<bounds.left-1||r.right>bounds.right+1
            })
          }
          return el.clientWidth>0&&el.scrollWidth>el.clientWidth+1
        }
        return {size:getComputedStyle(node).fontSize,width:document.documentElement.scrollWidth,
                bad:[node,...node.querySelectorAll('div,span,b,button,label,select,audio')]
                    .filter(outside)
                    .map(el=>el.className||el.tagName)}
      },size)
      check(result.size===size+'px'&&result.width===width&&!result.bad.length,[width,size,name,result])
      layouts.push([name,width,size])
    }
    await page.evaluate(()=>document.documentElement.style.removeProperty('--ev-doc-font-size'))
    await page.setViewportSize({width,height:1650})
    await region.evaluate(node=>window.scrollBy({top:node.getBoundingClientRect().top-140,behavior:'instant'}))
    await region.screenshot({path:work+'/'+name+'-'+width+'.png'})
    await page.setViewportSize({width,height:900})
  }
  for(const width of [320,390,1280]){
    await page.setViewportSize({width,height:900})
    await page.emulateMedia({reducedMotion:'reduce',colorScheme:width===320?'dark':'light'})
    for(const [from,label,to,hash] of routes){
      await visit(from)
      if(from===model)await main.locator('summary').filter({hasText:'交换 C 和 J 后'}).click()
      await main.getByRole('link',{name:label,exact:true}).click()
      await page.waitForURL(base+to+'#'+hash)
      await main.locator('#'+hash).waitFor()
      check(await page.evaluate(()=>document.documentElement.scrollWidth===innerWidth),from+' width '+width)
    }
    const swap=main.getByRole('region',{name:'换两题的路线'})
    await swap.getByRole('button',{name:'交换两题'}).press('Enter')
    check((await swap.locator('.result').textContent()).includes('A、B、J'),"C to J")
    await layout(swap,'swap',width)
    await swap.getByRole('button',{name:'重置'}).click()
    check((await swap.locator('.result').textContent()).includes('A、B、C'),"reset")
    if(width===390){
      swaps=await swap.evaluate(async (node,groups)=>{
        const ui=[]
        const current=()=>[...node.querySelectorAll('.card.long b')].map(b=>b.textContent).join('')
        for(const ids of groups){
          const change=(select,value)=>{
            select.value=value
            select.dispatchEvent(new Event('change',{bubbles:true}))
          }
          const remove=[...current()].filter(id=>!ids.includes(id))
          const add=[...ids].filter(id=>!current().includes(id))
          for(let i=0;i<remove.length;i++){
            const [a,b]=node.querySelectorAll('select')
            change(a,remove[i]);change(b,add[i])
            await Promise.resolve()
            node.querySelector('button.main').click()
            await Promise.resolve()
          }
          if(current()!==ids)throw Error('swap '+ids)
          ui.push([current(),...[...node.querySelectorAll('.tally b')].map(el=>el.textContent)])
        }
        return ui
      },letters)
      await take(model)
    }
    await openAnswers(model,3)
    await visit(lab+'#covered-outcomes')
    await openAnswers(lab,1)
    if(width===390)await take(lab)
    await visit(voice+'#hear-time')
    const panel=main.getByRole('region',{name:'两段提示音共响了多久'})
    for(const [i,record] of view.clips.entries()){
      const select=panel.locator('select')
      if(i>0)await select.press('ArrowDown')
      await page.waitForFunction(label=>{
        const a=document.querySelector('main .study audio')
        return a&&a.currentSrc.endsWith('/'+label+'.wav')&&a.readyState>=1
      },record.clip)
      const info=await panel.evaluate((el,play)=>{
        const player=el.querySelector('audio')
        return {duration:player.duration,src:new URL(player.currentSrc).pathname,
                text:el.querySelector('.result strong').textContent,
                bars:[...el.querySelectorAll('.rail')].map(r=>{
                  const {left,width}=r.getBoundingClientRect()
                  return [...r.children].map(child=>{
                    const b=child.getBoundingClientRect()
                    return [b.left,b.right].map(x=>Math.round((x-left)*1500/width))
                  })
                })}
      },i)
      check(info.duration===1.5&&info.text===record.ms+' 毫秒，共 '+record.frames+' 个采样帧'&&
            JSON.stringify(info.bars)===JSON.stringify([record.low,record.high,record.both]),info)
      await panel.locator('audio').evaluate(async a=>{a.muted=true; await a.play()})
      await page.waitForFunction(()=>document.querySelector('main .study audio').currentTime>.1)
      await panel.locator('audio').evaluate(a=>{a.pause();a.currentTime=0})
      clips.push([width,info])
      if(i===1)await layout(panel,'audio',width)
    }
    await openAnswers(voice,3)
    if(width===390)await take(voice)
    await visit(paper+'#predict-before-reveal')
    const chart=main.getByRole('region',{name:'从四个观测点预测第 128 步'})
    const fixed=x=>x.toFixed(5)
    for(const idx of (width===390?[0,1,3,4,2]:[2])){
      await chart.locator('select').selectOption(String(idx))
      check(await chart.locator('.readings b').count()===4 && !await chart.locator('.observed').count(),'solution leaked')
      const button=chart.locator('button.main')
      await button.press('Space')
      const ui=await chart.evaluate(node=>({
        readings:[...node.querySelectorAll('.readings b')].map(x=>x.textContent),
        estimates:[...node.querySelectorAll('[data-method]')].map(el=>[
          el.dataset.method,el.querySelector('b').textContent,el.querySelector('.error').textContent]),
        coords:node.querySelector('polyline').getAttribute('points').split(' ').map(p=>p.split(',').map(Number)),
        diamond:parseFloat(node.querySelector('.diamond').style.top),
        actual:node.querySelector('.observed b').textContent
      }))
      const row=view.series[idx]
      check(JSON.stringify(ui.readings)===JSON.stringify(row.measurements.map(fixed))&&ui.actual===fixed(row.measurements[7]),ui)
      check(ui.estimates.length===3&&ui.estimates.every(([key,num,err])=>num===fixed(row.estimates[key])&&
              err==='相差 '+fixed(Math.abs(row.estimates[key]-row.measurements[7]))),ui)
      check(ui.coords.length===8&&ui.coords.every(([x,y],i)=>Math.abs(x-i*100/7)<.001&&
            Math.abs(y-200*(5.7-row.measurements[i]))<.001)&&Math.abs(ui.diamond-200*(5.7-row.estimates.inverse_sqrt))<.001,ui)
      forecasts.push({width,idx,ui})
    }
    await layout(chart,'forecast',width)
    await chart.getByRole('button',{name:'盖住后四次观测'}).click()
    check(await chart.locator('.dot').count()===4,'cover')
    await openAnswers(paper,4)
    if(width===390)await take(paper)
    await visit('')
    await page.getByRole('button',{name:'搜索教程'}).click()
    const search=page.locator('.VPLocalSearchBox')
    await search.locator('input[type=search]').fill('能猜到第 128 步吗')
    const hit=search.locator('a.result').filter({hasText:'能猜到第 128 步吗'}).first()
    await hit.focus()
    await hit.press('Enter')
    await page.waitForURL(base+paper+'#predict-before-reveal')
    const p=main.locator('p').filter({hasText:'若挑最低的那个点交卷'}).first()
    await p.waitFor()
    await page.getByRole('button',{name:'收藏本篇',exact:true}).click()
    await p.evaluate(el=>{
      const r=el.getBoundingClientRect()
      window.scrollBy({top:r.top+r.height*.25-128,behavior:'instant'})
    })
    await page.waitForFunction(()=>{
      const s=JSON.parse(localStorage.getItem('llm0-reading-bookmark:'+location.pathname)||'null')
      return s?.position?.heading==='predict-before-reveal'&&s.position.tag==='P'&&Math.abs(s.scrollY-scrollY)<2
    })
    const before=(await p.boundingBox()).y
    await visit('reading')
    await page.locator('.reading-library ol a').filter({hasText:'带读 GPT-4 技术报告'}).click()
    await page.waitForFunction(y=>{
      const para=[...document.querySelectorAll('main p')].find(e=>e.textContent.includes('若挑最低的那个点交卷'))
      return para&&Math.abs(para.getBoundingClientRect().y-y)<16
    },before)
    const after=(await p.boundingBox()).y
    await page.getByRole('button',{name:'已收藏',exact:true}).click()
    await page.getByRole('button',{name:'收藏本篇',exact:true}).waitFor()
    returns.push({width,before,after})
  }
  check(errors.length===0,errors)
  return {routes,forecasts,clips,swaps,questions,layouts,returns,downloads,errors}
}
