async page=>{
  const config=__CONFIG__
  const {base,work,data}=config
  const pages=["labs/glm-blank-infilling","labs/glm130b-gradient-shrink","labs/chatglm-context-budget","papers/glm","papers/glm130b","papers/chatglm"]
  const targets=[[["为什么第 46 号位置在第一层还看不出问题？","0.00208272"],["少算四个结束符，会把这一段的分母写成多少？","12 个目标"],["两端各拿两段，为什么还要先交换目标数？","1/34"],["第四步保存以后，怎样检查第五步确实接着走？","117 个目标"]],[["梯度从 0.8974 降到 0.08974，为什么表的改变量几乎一样？","0.00019166"],["为什么没碰位置表，它的梯度也会跟着变？","0.10695"],["把输入梯度缩到零，输出那条路也断了吗？","33,536"],["第八步的差值能单独归因于这一次缩放吗？","历史矩"]],[["提示长 8、用两组 K/V，选出 18 时缓存里有 18 吗？","9 个位置"],["同样十个位置，为什么这里要 2,560 字节？","2,560"],["新送入的符号只有一行，为什么不能只让它读第零列？","0.63824"],["八个查询头分给四张卡，两组 K/V 会怎样分？","0、0、1、1"]]]
  const links=[
    [pages[3],'四层补空网络',pages[0]+'#leak-by-layer'],
    [pages[4],'四层模型的第一步',pages[1]+'#word-update'],
    [pages[5],'逐步续接练习',pages[2]+'#three-outputs'],
    [pages[1],'补空与断点练习',pages[0]+'#leak-by-layer'],
    [pages[0],'双副本权重练习','course/12-training-systems/data-parallel-training#half-on-one-side']
  ]
  const exercise=['leak','step','cache']
  const runs=[]
  const main=page.locator("main .vp-doc")
  const layouts=[],questions=[],routes=[],errors=[],returns=[],downloads=[]
  const check=(ok,reason)=>{if(!ok)throw Error(JSON.stringify(reason))}
  page.on('pageerror',e=>errors.push(String(e.message)))
  page.on('console',m=>{if(/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  async function visit(slug){
    await page.goto(base+slug)
    await page.waitForFunction(()=>Boolean(document.querySelector('#app')?.__vue_app__))
  }
  async function layout(box,width,kind){
    for(const size of [16,19,22]){
      const data=await box.evaluate((e,size)=>{
        document.documentElement.style.setProperty('--ev-doc-font-size',size+'px')
        const bad=[e,...e.querySelectorAll('span,strong,i,label,select,p,div')].filter(n=>n.clientWidth>1&&n.scrollWidth>n.clientWidth+1)
        return [document.documentElement.scrollWidth,getComputedStyle(e).fontSize,bad.map(n=>n.className||n.tagName)]
      },size)
      check(data[0]===width&&data[1]===size+'px'&&!data[2].length,[kind,width,size,data])
      layouts.push([kind,width,size])
    }
    await page.evaluate(()=>document.documentElement.style.removeProperty('--ev-doc-font-size'))
  }
  async function snap(box,name,width){
    await page.setViewportSize({width,height:2100})
    await box.evaluate(e=>window.scrollBy({top:e.getBoundingClientRect().top-150,behavior:'instant'}))
    await box.screenshot({path:work+'/'+name+'-'+width+'.png'})
    await page.setViewportSize({width,height:900})
  }
  async function widget(mode,width){
    const box=main.locator('[data-walk="'+mode+'"]')
    await box.waitFor()
    await layout(box,width,mode)
    await snap(box,mode,width)
    const first=box.locator('select').first()
    await first.focus()
    await first.press('End')
    await first.press('Enter')
    check(await first.inputValue()===(mode==='cache'?'3':'43'),[mode,'end'])
    if(mode==='step'){
      await box.locator('select').nth(1).selectOption('7')
      await box.locator('select').nth(2).selectOption('0')
      await snap(box,'gradient',width)
    }
    const result=await box.evaluate(async(el,{data,mode,width})=>{
      const fields=[...el.querySelectorAll('select')]
      const expect=(ok,v)=>{if(!ok)throw Error(JSON.stringify([mode,v]))}
      let checks=0
      const text=q=>[...el.querySelectorAll(q)].map(e=>e.textContent.trim())
      const pick=async args=>{
        for(const [i,v] of args.entries()){
          fields[i].value=String(v)
          fields[i].dispatchEvent(new Event('change',{bubbles:true}))
        }
        await Promise.resolve()
        expect(document.documentElement.scrollWidth===width,['viewport',args])
        checks++
      }
      const bars=(vs,limit)=>{
        const a=text('.reading strong')
        expect(a.join()===vs.map(x=>x.toFixed(8)).join(),['values',vs,a])
        const b=[...el.querySelectorAll('.meter i')]
        expect(b.length===vs.length&&b.every((e,i)=>Math.abs(parseFloat(e.style.width)-100*vs[i]/limit)<.001),['bars',vs])
      }
      if(mode==='cache'){
        for(const [i,tokens] of data.tokens.entries())for(let j=0;j<3;j++){
          await pick([i,j])
          const n=i<2?8:32
          const g=i%2?4:2
          const got=text('.strip strong')
          expect(got.join()===tokens.map((v,k)=>k<=j?v:'—').join(),got)
          expect(el.querySelectorAll('.past').length===j&&text('.last strong')[0]===String(tokens[j]),[i,j])
          expect(text('.line strong').join()===[n+' + '+j+' = '+(n+j),128*(n+j)*g+' 字节'].join(),text('.line strong'))
        }
      }else for(const [seed,t] of Object.entries(data.traces)){
        if(mode==='leak'){
          for(const wrong of [0,1]){
            await pick([seed,wrong])
            bars(t.leak.map(x=>wrong?x:0),Math.max(...t.leak))
          }
        }else{
          for(let j=0;j<8;j++)for(let metric=0;metric<4;metric++){
            await pick([seed,j,metric])
            const v=t.tracks.map(track=>track[j][metric])
            bars(v,Math.max(...v))
            const ratio=v.slice(1).map(x=>(100*x/v[0]).toFixed(2)+'%')
            expect(text('.note b').join()===ratio.join(),[j,metric,ratio])
            expect(fields[1].selectedOptions[0].textContent.includes('（'+data.counts[j].reduce((a,b)=>a+b)+' 个目标）'),j)
          }
        }
      }
      return {width,mode,checks}
    },{data,mode,width})
    runs.push(result)
  }
  for(const width of [320,390,1280]){
    await page.setViewportSize({width,height:900})
    await page.emulateMedia({reducedMotion:'reduce',colorScheme:width===320?'dark':'light'})
    for(const [index,slug] of pages.slice(0,3).entries()){
      await visit(slug)
      await widget(exercise[index],width)
      for(const [title,answer] of targets[index]){
        const btn=main.locator('details.check-question summary').filter({hasText:title})
        check(await btn.count()===1,[title,slug])
        await btn.press('Enter')
        const data=await btn.evaluate(e=>[e.parentElement.open,e.parentElement.textContent,document.documentElement.scrollWidth])
        check(data[0]&&data[1].includes(answer)&&data[2]===width,[slug,title,data[2],answer])
        await btn.press('Space')
        check(!await btn.evaluate(e=>e.parentElement.open),title)
        questions.push([width,title])
      }
      if(width===390){
        const name='glm-windows'
        const link=main.locator('a[href$="/'+name+'.zip"]')
        const [file]=await Promise.all([page.waitForEvent('download'),link.click()])
        check(!await file.failure()&&file.suggestedFilename()===name+'.zip',slug)
        const dst=exercise[index]
        await file.saveAs(work+'/'+dst+'.zip')
        downloads.push(dst)
      }
    }
    for(const [from,title,to] of links){
      await visit(from)
      const link=main.getByRole('link',{name:title,exact:true,includeHidden:true})
      check(await link.count()===1,[title,from])
      await link.evaluate(e=>{const block=e.closest('details');if(block)block.open=true})
      await link.click()
      await page.waitForURL(base+to)
      await main.locator('#'+to.split('#')[1]).waitFor()
      routes.push([width,from,to])
    }
    await visit('')
    await page.getByRole('button',{name:'搜索教程'}).click()
    const search=page.locator('.VPLocalSearchBox')
    await search.locator('input[type=search]').fill('缓存为什么只多两个位置')
    const hit=search.locator('a.result').filter({hasText:'缓存为什么只多两个位置'}).first()
    await hit.focus()
    await hit.press('Enter')
    await page.waitForURL(base+pages[2]+'#three-outputs')
    const p=main.locator('p').filter({hasText:'给模型八个编号'}).first()
    await p.waitFor()
    await page.getByRole('button',{name:'收藏本篇',exact:true}).click()
    await p.evaluate(el=>window.scrollBy({top:el.getBoundingClientRect().top-106,behavior:'instant'}))
    await page.waitForFunction(()=>{
      const s=JSON.parse(localStorage.getItem('llm0-reading-bookmark:'+location.pathname)||'null')
      return s?.position?.heading==='three-outputs'&&s.position.tag==='P'&&Math.abs(s.scrollY-scrollY)<2
    })
    const before=(await p.boundingBox()).y
    await visit('reading')
    await page.locator('.reading-library ol a').filter({hasText:'先认清发布版本'}).click()
    await page.waitForFunction(y=>{
      const el=[...document.querySelectorAll('main p')].find(e=>e.textContent.includes('给模型八个编号'))
      return el&&Math.abs(el.getBoundingClientRect().y-y)<16
    },before)
    const after=(await p.boundingBox()).y
    await page.getByRole('button',{name:'已收藏',exact:true}).click()
    await page.getByRole('button',{name:'收藏本篇',exact:true}).waitFor()
    returns.push({width,before,after})
  }


  check(!errors.length,errors)
  return {runs,layouts,questions,routes,errors,returns,downloads}
}
