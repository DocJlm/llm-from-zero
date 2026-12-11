async page=>{
  const config=__CONFIG__
  const {base,work}=config
  const pages=["course/12-training-systems/data-parallel-training","labs/microbatch-reduction","papers/ultrascale-pipeline","models/tulu-post-training","labs/glm45-reward-gradients","models/minimax-m4","papers/probe-controls","course/14-evaluation-reliability/observing-and-intervening"]
  const [dp,lab,book,tulu,glm,m4,probePage,observing]=pages
  const targets=[[["三道题在左边，一道题在右边，右边那道题能占多少？","三批"],["两端最后一批都没有目标，第二次反向还传了什么？","0.10436174"],["第一次没有负数，为什么同步后会变成负数？","0.16744516"]],[["两端都拿到四个位置，为什么合并时不能只看四比四？","五个位置"],["八个开关里，恰好一端没有目标的选法有多少？","156"]],[["十二个数分两桶发送，每个数要除两次吗？","另一只桶"],["把一个桶拆成两个，发出的数据量也变成两倍吗？","24 字节"]],[["检查原文与允许分别删行，得到的奖励差一样吗？","甲得 1"],["把奖励头的一个读数复制成 128,264 份，就能接着写回执吗？","归一化后"]],[["两份奖励没动，短回答的优势怎么会不够用了？","有把握"],["按回答平均的梯度恰好为零时，起点是多少？","0.88137"],["一组回答全拿满分，和只在某个起点梯度为零，有什么区别？","满分"]],[["同样是六帧，为什么会相差六个视觉位置？","AB、CC"],["选中 128 块，已有 96 块在显存，还要取回多少字节？","131,072"],["提前两层选块，最前面的两层向哪里取更早的残差？","第 2 层"]],[["真实词性从 84.04% 降到 65.76%，能说模型忘记了词性吗？","3,832"],["控制任务为什么可以用全对词形数直接除，真实任务却不行？","0.75"],["把种子从 17 换成 29，哪一组控制成绩一定不变？","261"],["原论文表 2 的选择性上升了，哪张卷子的成绩下降得更多？","6.0"]],[["查表练习里，常见词反复出现，会让哪一种准确率更受它影响？","十道题"]]]
  const links=[
    [dp,'流水线实验',lab+'#same-eight-different-split'],
    [lab,'两端的计算记录',dp+'#half-on-one-side'],
    [dp,'梯度桶的带读',book+'#bucket-or-log'],
    [book,'第十二编的双副本练习',dp+'#half-on-one-side'],
    [tulu,'换一个参数起点',glm+'#same-reward-new-start'],
    [glm,'两份回执的例子',tulu+'#receipt-credit'],
    [m4,'临时文件实验','labs/lookahead-kv#cache-walk'],
    [observing,'每个词形一票',probePage+'#word-or-position']
  ]
  const main=page.locator("main .vp-doc")
  const layouts=[],questions=[],routes=[],errors=[],returns=[],downloads=[],rank=[],probe=[],signs=[]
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
  async function shares(width){
    const box=main.getByRole('region',{name:'两份副本怎样分到权重'})
    const inputs=box.locator('select')
    check((await box.locator('.final').textContent()).trim()==='−0.01524628','half')
    await layout(box,width,'shares')
    await snap(box,'empty',width)
    await inputs.nth(1).focus()
    await inputs.nth(1).press('Home')
    await inputs.nth(1).press('Enter')
    check((await box.locator('.final').textContent()).trim()==='−0.03049255','full')
    await inputs.nth(0).selectOption('1')
    await inputs.nth(1).selectOption('1')
    await snap(box,'thirds',width)
    rank.push(await box.evaluate(async(el,records)=>{
      const fields=el.querySelectorAll('select')
      const values=selector=>[...el.querySelectorAll(selector)].map(x=>x.textContent.trim())
      const close=(s,n)=>Math.abs(Number(s.replace('−','-'))-n)<5.01e-9
      const test=(ok,msg)=>{if(!ok)throw Error('rank '+JSON.stringify(msg))}
      let count=0
      for(const [i,r] of records.entries())for(const k of [0,1,2]){
        for(const [j,v] of [i,k].entries()){
          fields[j].value=String(v)
          fields[j].dispatchEvent(new Event('change',{bubbles:true}))
        }
        await Promise.resolve()
        test(values('.caption span').map(s=>parseInt(s)).join()==r.counts.join(),[i,k,'counts'])
        const row=r.rows[k]
        if(!row){
          test(values('.empty').length===1&&!values('.final').length&&!values('.bar').length,[i,k,'skip'])
        }else{
          const shares=values('.sub strong')
          test(shares.join()===row.shares.join()&&shares.length===2,[i,k,'fraction'])
          test(values('.slot').join()===row.divisors.map(d=>d?'1/'+d:'—').join(),[i,k,'slots'])
          test(values('.early').length===2&&values('.early').every((s,j)=>close(s,row.early[j])),[i,k,'early'])
          test(close(values('.final')[0],row.first),[i,k,'first'])
          test(el.querySelectorAll('.bar i').length===2,[i,k,'bars'])
          el.querySelectorAll('.bar i').forEach((bar,j)=>{
            const [a,b=1]=row.shares[j].split('/').map(Number)
            test(Math.abs(parseFloat(bar.style.width)-100*a/b)<.001,[i,k,j])
          })
        }
        count++
      }
      return count
    },config.rank))
  }
  async function tallies(width){
    const box=main.getByRole('region',{name:'给位置和词形分别计分'})
    await layout(box,width,'probe')
    await snap(box,'all',width)
    await box.locator('select').nth(1).selectOption('several_train_tags')
    await snap(box,'multiple',width)
    probe.push(await box.evaluate(async(el,table)=>{
      const fields=el.querySelectorAll('select')
      const test=(ok,msg)=>{if(!ok)throw Error('probe '+JSON.stringify(msg))}
      const number=s=>parseFloat(s.replaceAll(',','').replace('−','-'))
      let count=0
      for(const [split,groups] of Object.entries(table))for(const [name,r] of Object.entries(groups))for(const seed of [1,2]){
        for(const [j,v] of [split,name,seed].entries()){
          fields[j].value=String(v)
          fields[j].dispatchEvent(new Event('change',{bubbles:true}))
        }
        await Promise.resolve()
        const parts=el.querySelectorAll('.result')
        test(parts.length===2,[split,name])
        for(const [i,part] of [...parts].entries()){
          const n=i===0?r.positions:r.types
          const vals=i===0?r.hits.map(v=>v/n):r.by_type
          test(number(part.querySelector('.count').textContent)===n,[split,name,'count'])
          const bars=part.querySelectorAll('.ruler')
          test(bars.length===2,[split,name,'rows'])
          for(const [k,v] of [vals[0],vals[seed]].entries()){
            test(Math.abs(number(bars[k].querySelector('strong').textContent)-100*v)<.00501,[split,name,'percent'])
            test(Math.abs(parseFloat(bars[k].querySelector('i').style.width)-100*v)<.001,[split,name,'width'])
          }
          test(Math.abs(number(part.querySelector('.gap b').textContent)-100*(vals[0]-vals[seed]))<.00501,[name,'delta'])
        }
        const counters=[...el.querySelectorAll('p strong')].map(e=>number(e.textContent))
        test(counters.join()===[r.hits[0],r.hits[seed]].join(),[name,counters])
        count++
      }
      return count
    },config.probe))
  }
  for(const width of [320,390,1280]){
    await page.setViewportSize({width,height:900})
    await page.emulateMedia({reducedMotion:'reduce',colorScheme:width===320?'dark':'light'})
    for(const [index,slug] of pages.entries()){
      await visit(slug)
      if(slug===dp)await shares(width)
      if(slug===probePage)await tallies(width)
      if(slug===glm){
        const toy=main.locator('[data-reward-mode="reduction"]')
        for(const {theta,gradients} of config.glm){
          await toy.locator('input[type=text]').fill(String(theta))
          const vals=(await toy.locator('[data-value="gradient"]').allTextContents()).map(x=>Number(x.replace('−','-')))
          check(vals.length===2&&vals.every((v,j)=>Math.abs(v-gradients[j])<.00000051),[theta,vals])
        }
        signs.push(config.glm.length)
      }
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
      if(width===390&&[dp,lab,probePage].includes(slug)){
        const name=slug===probePage?'probe-types':'rank-shares'
        const link=main.locator('a[href$="/'+name+'.zip"]')
        const [file]=await Promise.all([page.waitForEvent('download'),link.click()])
        check(!await file.failure()&&file.suggestedFilename()===name+'.zip',slug)
        const dst=slug===lab?'second':name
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
    await search.locator('input[type=search]').fill('给每个词形一票')
    const hit=search.locator('a.result').filter({hasText:'给每个词形一票'}).first()
    await hit.focus()
    await hit.press('Enter')
    await page.waitForURL(base+probePage+'#word-or-position')
    const p=main.locator('p').filter({hasText:'假设一份小测验里'}).first()
    await p.waitFor()
    await page.getByRole('button',{name:'收藏本篇',exact:true}).click()
    await p.evaluate(el=>window.scrollBy({top:el.getBoundingClientRect().top-106,behavior:'instant'}))
    await page.waitForFunction(()=>{
      const s=JSON.parse(localStorage.getItem('llm0-reading-bookmark:'+location.pathname)||'null')
      return s?.position?.heading==='word-or-position'&&s.position.tag==='P'&&Math.abs(s.scrollY-scrollY)<2
    })
    const before=(await p.boundingBox()).y
    await visit('reading')
    await page.locator('.reading-library ol a').filter({hasText:'带读词性探针'}).click()
    await page.waitForFunction(y=>{
      const el=[...document.querySelectorAll('main p')].find(e=>e.textContent.includes('假设一份小测验里'))
      return el&&Math.abs(el.getBoundingClientRect().y-y)<16
    },before)
    const after=(await p.boundingBox()).y
    await page.getByRole('button',{name:'已收藏',exact:true}).click()
    await page.getByRole('button',{name:'收藏本篇',exact:true}).waitFor()
    returns.push({width,before,after})
  }


  check(!errors.length,errors)
  return {rank,probe,signs,layouts,questions,routes,errors,returns,downloads}
}
