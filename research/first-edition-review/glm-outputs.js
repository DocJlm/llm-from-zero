async page=>{
  const config=__CONFIG__
  const {base,work}=config
  const pages=["labs/glmv-curriculum-sampling","labs/glm5-async-credit","labs/bebop-rejection","labs/sao-credit","labs/mhc-mixing"]
  const targets=[[["每组四个回答，十组里平均有 8.75 组有效，能保证至少八组吗？","88.05%"],["想少生成一些回答，应该只挑有效率更高的 K 吗？","1024/127"],["把缺失的十份回答都判错，会改变哪一项？","90.5%"]],[["比值等于 1，把它换成常数 1 会影响求导吗？","−1.17233"],["只看最后一次采样的版本，会留下哪一条旧动作？","落后 5"],["三条回答补成四行，为什么平均奖励从三分之一变成一半？","总权重 3"]],[["草稿从来不提第三个符号，最终还能输出它吗？","更正分支"],["为什么选最常见的草稿，有时比按概率抽草稿更常通过？","0.44"],["平均接受 1.12 个草稿，为什么一轮却输出 2.12 个符号？","53/25"]],[["错误递推得到 1.446，哪一步把 8 带进来的？","−7.06"],["把 λ 改成 1，测试通过能证明观察行已被跳过吗？","抵消"]],[["两个不同的输入，怎样得到相同的平均结果？","0、0"],["最后一次按行归一化，为什么还要看列？","1.02439019"],["把权重固定时方向不放大，输入改变权重后呢？","五倍"]]]
  const probes=[["按平均数安排八组的预算","labs/glmv-curriculum-sampling#group-budget"],["两次更新走反了","labs/glm5-async-credit#frozen-ratio"],["缺的概率怎样补回","labs/bebop-rejection#missing-mass"],["前一个动作为什么还会变","labs/sao-credit#observation-row"],["还能找回原来的两个人","labs/mhc-mixing#same-total"]]
  const errors=[],questions=[],links=[],hits=[],downloads=[],layouts=[]
  const main=page.locator("main .vp-doc")
  const check=(ok,m)=>{if(!ok)throw Error(JSON.stringify(m))}
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  async function visit(slug){
    await page.goto(base+slug)
    await page.waitForFunction(()=>Boolean(document.querySelector('#app')?.__vue_app__))
  }
  for(const width of [320,390,1280]){
    await page.setViewportSize({width,height:900})
    await page.emulateMedia({reducedMotion:'reduce',colorScheme:width===320?'dark':'light'})
    for(const [i,slug] of pages.entries()){
      await visit(slug)
      const anchors=main.locator('a[href$=".zip"]')
      const hrefs=await anchors.evaluateAll(nodes=>nodes.map(n=>[n.innerText.trim(),new URL(n.href).pathname]))
      check(hrefs.length===(i<3?2:1),[slug,hrefs])
      check(hrefs[0][1].endsWith('/'+slug.slice(5)+(i<3?'-v2.zip':'-v1.zip')),[slug,hrefs])
      if(i<3){
        check(hrefs[0][0].includes('第二版练习包')&&hrefs[1][0]==='第一版存档'&&hrefs[1][1]===hrefs[0][1].replace('-v2.zip','-v1.zip'),hrefs)
        const source=main.getByRole('link',{name:'第二版程序文本',exact:true})
        check((await source.getAttribute('href')).endsWith('/run-v2.py.txt'),slug)
      }
      links.push([slug,width,hrefs])
      if(width===390){
        for(const [j,[label,href]] of hrefs.entries()){
          const [file]=await Promise.all([page.waitForEvent("download"),anchors.nth(j).click()])
          const name=href.split('/').pop()
          check(!await file.failure()&&file.suggestedFilename()===name,[label,href])
          await file.saveAs(work+'/'+name)
          downloads.push(name)
        }
      }
      const cards=main.locator('details.check-question')
      check((await cards.count())===targets[i].length,slug)
      for(const [j,[title,answer]] of targets[i].entries()){
        const box=cards.nth(j),button=box.locator('summary')
        check((await button.innerText()).trim().includes(title),[slug,title])
        await button.press('Enter')
        const visible=await box.evaluate(e=>[e.open,e.innerText])
        check(visible[0]&&visible[1].includes(answer),[title,answer,visible[1]])
        const bad=await box.evaluate((e,width)=>{
          const out=[]
          const root=document.documentElement
          for(const size of [16,19,22]){
            root.style.setProperty('--ev-doc-font-size',size+'px')
            if(root.scrollWidth!==width||e.scrollWidth>e.clientWidth+1)out.push([size,root.scrollWidth,e.scrollWidth,e.clientWidth])
          }
          root.style.removeProperty('--ev-doc-font-size')
          return out
        },width)
        check(!bad.length,[slug,width,title,bad])
        layouts.push([slug,width,j])
        if(!j){
          await page.setViewportSize({width,height:1400})
          await box.evaluate(e=>window.scrollBy({top:e.getBoundingClientRect().top-130,behavior:'instant'}))
          await box.screenshot({path:work+'/'+i+'-'+width+'.png'})
          await page.setViewportSize({width,height:900})
        }
        await button.press("Space")
        check(!await box.evaluate(e=>e.open),title)
        questions.push([width,title])
      }
    }
    for(const [query,destination] of probes){
      await visit('')
      await page.getByRole('button',{name:'搜索教程'}).click()
      const search=page.locator('.VPLocalSearchBox')
      await search.locator('input[type=search]').fill(query)
      const result=search.locator('a.result').first()
      await result.focus()
      await result.press('Enter')
      await page.waitForURL(base+destination)
      await main.locator('#'+destination.split('#')[1]).waitFor()
      hits.push([width,query,destination])
    }
  }
  check(!errors.length,errors)
  return {errors,questions,links,hits,downloads,layouts}
}
