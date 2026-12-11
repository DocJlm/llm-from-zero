async page=>{
  const config=__CONFIG__
  const {base,work}=config
  const pages=["labs/research-question","labs/evidence-reading","labs/replication-target"]
  const targets=[[["只查输入 (2, −1)，见到 5 能排除哪一种错误？","基座的第一个数"],["B 为零时四行都对，可以删掉非零组吗？","分支"],["只准再选一个输入，为什么 (1, 0) 也能用？","2、3、4"]],[["先取字典再切评估，为什么两份记录一份变、一份没变？","独立存储"],["同一组键名能证明权重还没合并吗？","同样四个字段"],["保存 A 和 B 后，读者还要知道什么？","缩放"]],[["第二次切到评估，15 会继续涨到 20 吗？","第一次读入"],["增量配错误基座，为什么还有一行能对上？","第一个坐标是 0"],["普通线性层为什么有一半条件符合？","16 组"]]]
  const probes=[["哪一个输入能揭开重复相加","labs/research-question#find-repeat"],["提前取出的字典为什么跟着变了","labs/evidence-reading#early-dictionary"],["输出怎么多了五","labs/replication-target#extra-five"]]
  const errors=[],questions=[],links=[],hits=[],downloads=[],layouts=[],states=[]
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
      const count=i===1?2:3
      check(new Set(hrefs.map(v=>v[1])).size===count && hrefs.length===count,[slug,hrefs])
      check(hrefs.at(-1)[1].endsWith('/adapter-reload/adapter-reload.zip'),hrefs)
      check(hrefs.every(v=>v[1].startsWith('/llm-from-zero/labs/')),hrefs)
      const section=main.locator('.reload')
      const select=section.locator('select')
      const buttons=section.locator('button')
      const record=[]
      async function verifyValues(loc,expected){
        const got=(await loc.allTextContents()).map(s=>s.trim())
        check(JSON.stringify(got)===JSON.stringify(expected),[slug,got,expected])
      }
      async function view(){
        const failures=await section.evaluate((el,width)=>{
          const root=document.documentElement,errors=[]
          for(const n of [16,19,22]){
            root.style.setProperty('--ev-doc-font-size',n+'px')
            if(root.scrollWidth!==width)errors.push(['root',n,root.scrollWidth,width])
            for(const x of [el,...el.querySelectorAll('button, .matrix, label, .duo,.row,.trail, p')]){
              if(x.scrollWidth>x.clientWidth+1)errors.push([n,x.className,x.tagName,x.scrollWidth,x.clientWidth])
            }
          }
          root.style.removeProperty('--ev-doc-font-size')
          return errors
        },width)
        check(!failures.length,[slug,width,failures])
      }
      if(i===0){
        for(const zero of [true,false]){
          const switcher=section.getByRole('checkbox')
          await switcher.press("Space")
          check((await switcher.isChecked())===zero,zero)
          for(const [idx,[a,b]] of [[2,-1],[1,0],[0,1],[3,1]].entries()){
            await buttons.nth(idx).press('Enter')
            const raw=2*a-b
            const delta=zero?0:a+2*b
            await verifyValues(section.locator('.row b'),[raw,delta].map(String))
            await verifyValues(section.locator('.duo strong'),[raw+delta,raw+2*delta].map(String))
            await view()
            record.push([zero,idx,raw,delta])
          }
        }
      }else if(i===1){
        for(const idx of [0,1,2,3]){
          await select.selectOption(String(idx))
          const w=idx===3?'(3, 1)':'(2, -1)'
          await verifyValues(section.locator('.trail b'),['(2, -1)','(2, -1)',w,w])
          await verifyValues(section.locator('.keys'),['bias · lora_A · lora_B · weight'])
          check((await section.locator('p').innerText()).includes('merged'),idx)
          await view()
          record.push([idx,w])
        }
      }else{
        for(const idx of [0,1,2,3]){
          await select.first().selectOption(String(idx))
          const fused=idx===3
          for(const kind of ['dense','adapter','wrong','full']){
            await select.nth(1).selectOption(kind)
            const gold=[5,3,1,10]
            const result=kind==='wrong'?[7,4,1,13]:kind==='full'&&fused?[5,4,3,15]:
                         kind==='dense'&&!fused?[5,2,-1,5]:gold
            const diff=result.map((v,t)=>v-gold[t])
            const n=diff.filter(v=>v===0).length
            await verifyValues(section.locator('.example b'),result.map(String))
            await verifyValues(section.locator('.example strong'),diff.map(String))
            await verifyValues(section.locator('.verdict b'),['第一次相符 '+n+'/4'])
            await verifyValues(section.locator('.verdict strong'),[n===4?'五次均符合':'五次中有失配'])
            await verifyValues(section.locator('.keys'),[kind==='dense'?'bias · weight':kind==='full'?'bias · lora_A · lora_B · weight':'lora_A · lora_B'])
            await view()
            record.push([idx,kind,result])
          }
        }
      }
      states.push([slug,width,record])
      await page.setViewportSize({width,height:1800})
      await section.evaluate(e=>window.scrollBy({top:e.getBoundingClientRect().top-130,behavior:'instant'}))
      await section.screenshot({path:work+'/'+i+'-'+width+'.png'})
      await page.setViewportSize({width,height:900})
      links.push([slug,width,hrefs])
      if(width===390){
        for(const [j,[label,href]] of hrefs.entries()){
          if(downloads.includes(href.split('/').pop()))continue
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
  return {errors,questions,links,hits,downloads,layouts,states}
}
