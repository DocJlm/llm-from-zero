async page=>{
  const config=__CONFIG__
  const {base,work}=config
  const pages=["labs/small-lm-project","labs/capability-project","labs/assistant-research","labs/research-reporting"]
  const targets=[[["第 4 步两个文件的摘要不同，要立刻判恢复失败吗？","先各自"],["只有这份小包，可以声称刚刚载入了四份权重吗？","原审计"],["每步 64 个目标，为什么有人算出 640 次？","重复算了"]],[["只看问法 a，两边各对一题，原来那题还对吗？","换成了"],["同一答案的两种问法都要对，保持率为什么空着？","分母"],["两种问法至少一种对，适配后新增了哪件事实？","没有新增"]],[["P04 又少收到一段，完整题数为什么没扣第二次？","已经不完整"],["只报开发部分，能沿用全体增加的两题吗？","5/6"],["全体少了四次段落，能推出有四道题缺资料吗？","最少"]],[["把缺少的数写成 0，程序会当作主动报告不足吗？","空值"],["两份文字一模一样，为什么一份正确，另一份未结束？","结束标记"],["无依据作答率都是 0，怎样分清两次结果？","正确报告不足"]]]
  const probes=[["第四步的两个文件为什么不同","labs/small-lm-project#two-saves"],["两道题的交集在哪里","labs/capability-project#copy-overlap"],["四处缺口落在哪些题上","labs/assistant-research#missing-places"],["无依据作答为零","labs/research-reporting#zero-unsupported"]]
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
      const raw=await anchors.evaluateAll(nodes=>nodes.map(n=>[n.innerText.trim(),n.href]))
      const hrefs=raw.map(([label,href])=>{
        const link=new URL(href)
        const filename=link.pathname.split('/').pop()
        const release=config.attachments[filename]
        if(release){
          check(href===release.url,[slug,href,release.url])
          return [label,'/llm-from-zero/'+release.path]
        }
        check(link.origin===new URL(base).origin && !link.search && !link.hash,[slug,href])
        return [label,link.pathname]
      })
      check(new Set(hrefs.map(v=>v[1])).size===3 && hrefs.length===(i===1?4:3),[slug,hrefs])
      check(hrefs.at(-1)[1].endsWith('/project-walk/project-walk.zip'),hrefs)
      if(i===1)check(hrefs[0][1]===hrefs[2][1],hrefs)
      const section=main.locator('.project-walk')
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
            for(const x of [el,...el.querySelectorAll('button, .grid, label, .duo,.raw,.counts, .note')]){
              if(x.scrollWidth>x.clientWidth+1)errors.push([n,x.className,x.tagName,x.scrollWidth,x.clientWidth])
            }
          }
          root.style.removeProperty('--ev-doc-font-size')
          return errors
        },width)
        check(!failures.length,[slug,width,failures])
      }
      if(i===0){
        for(const [idx,same,ids] of [[0,true,['1a1480abd76e','1a1480abd76e']],[1,false,['f2d12f4ef883','a7bb0a37fece']]]){
          await buttons.nth(idx).press('Enter')
          await verifyValues(section.locator('.duo b'),ids)
          await verifyValues(section.locator('.line strong'),[same?'全长摘要相同':'全长摘要不同','9 项相同'])
          check(await section.locator('.fields span').count()===9,slug)
          await view()
          record.push([idx,ids])
        }
      }else if(i===1){
        for(const [key,vals] of [['g000',['答对','答错','答错','答错']],['g001',['答错','答错','答错','答错']],['g011',['答错','答对','答对','答对']]]){
          await select.nth(0).selectOption(key)
          await verifyValues(section.locator('.example strong'),vals)
          record.push(key)
        }
        for(const [rule,bins,rate] of [['any',[1,1,0,10],'1/2'],['both',[0,0,1,11],'无定义'],['each',[1,1,1,21],'1/2']]){
          await select.nth(1).selectOption(rule)
          await verifyValues(section.locator('.counts b'),bins.map(String))
          check((await section.locator('.note').innerText()).includes(rate),[rule,rate])
          await view()
          record.push([rule,bins,rate])
        }
      }else if(i===2){
        for(const [index,sums,ids,missing] of [[1,['1','2','5/6','5/6'],['P01'],3],[2,['3','2','9/12','11/12'],['P04','P05','P06'],5],
                       [0,['4','4','14/18','16/18'],['P01','P04','P05','P06'],8]]){
          await buttons.nth(index).press('Space')
          await verifyValues(section.locator('.example b'),ids)
          await verifyValues(section.locator('.summary strong'),sums)
          check(await section.locator('.absent').count()===missing,ids)
          await view()
          record.push([index,sums,missing])
        }
      }else{
        for(const [index,vals,label] of [[0,[5,11,0,0],'格式错误'],[1,[5,10,1,0],'无依据作答'],[3,[6,10,0,0],'未正常结束'],
                                        [4,[5,11,0,0],'格式错误'],[2,[5,10,0,1],'正确报告不足']]){
          await select.selectOption(String(index))
          await verifyValues(section.locator('.counts b'),vals.map(String))
          await verifyValues(section.locator('.line strong'),[label])
          await verifyValues(section.locator('.line b'),[index?'手写假设':'模型存档','这一份的归类'])
          if(index===2||index===3)check((await section.locator('.raw').innerText())==='{"status":"insufficient","value":null}',index)
          await view()
          record.push([index,label,vals])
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
          if(config.attachments[href.split('/').pop()]||downloads.includes(href.split('/').pop()))continue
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
