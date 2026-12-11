async page=>{
  const {base,work,rows}=__CONFIG__
  const [lab,paper,opt,chat,pipeline,dp]=["labs/microbatch-reduction","papers/ultrascale-pipeline","course/04-neural-networks/optimizers-and-learning-rate","course/10-finetuning/chat-templates-and-labels","course/12-training-systems/pipeline-parallel-training","course/12-training-systems/data-parallel-training"]
  const main=page.locator("main .vp-doc")
  const box=page.getByRole('region',{name:'八个位置的两种平均'})
  const checks=[
    [lab,[['从 0.4 出发','0.400072'],['关掉原例','合起来就是'],['换到按微批','0.60932484'],['原例已经有两个','0.94923']]],
    [paper,[['两幅吞吐图里','1.352'],['日志里同为','1.557841'],['梯度放大四倍','偏差修正'],['为什么第二步不能','0.001226']]],
    [opt,[['先把第一步的偏差','开方得到']]],
    [chat,[['把最后的 4 切掉','两个'],['两轮都出现过','第二轮找不到']]],
    [pipeline,[['只换前后向排程','0.013116']]],
    [dp,[['同一个 7','第一批']]]
  ]
  const links=[
    [chat,'整个累积窗口的有效目标数',dp+'#three-plus-one'],
    [dp,'截短后没有任何回答目标的微批',chat+'#cut-before-labels'],
    [pipeline,'两种平均的练习',lab+'#one-weight-two-ways'],
    [paper,'第四编的首步推导',opt+'#first-adam-step'],
    [opt,'比较第一步乘四、第二步改乘三的结果',paper+'#change-the-scale'],
    [lab,'两步优化器实验',paper+'#two-adam-steps']
  ]
  const layouts=[],questions=[],routes=[],errors=[],returns=[],downloads=[]
  let sweep
  const check=(ok,reason)=>{if(!ok)throw Error(JSON.stringify(reason))}
  page.on('pageerror',e=>errors.push(String(e.message)))
  page.on('console',m=>{if(/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  async function visit(slug){
    await page.goto(base+slug)
    await page.waitForFunction(()=>Boolean(document.querySelector('#app')?.__vue_app__))
  }
  async function snap(element,name,width){
    await page.setViewportSize({width,height:2290})
    await element.evaluate(e=>scrollBy({top:e.getBoundingClientRect().top-155,behavior:'instant'}))
    await element.screenshot({path:work+'/'+name+'-'+width+'.png'})
    await page.setViewportSize({width,height:900})
  }
  for(const width of [320,390,1280]){
    await page.setViewportSize({width,height:900})
    await page.emulateMedia({reducedMotion:'reduce',colorScheme:width===320?'dark':'light'})
    await visit(lab+'#one-weight-two-ways')
    await box.waitFor()
    const buttons=title=>box.getByRole('button',{name:title,exact:true})
    const slot=box.getByRole('checkbox',{name:'微批 1 左侧'})
    check(await slot.isChecked(),'partial')
    await slot.press('Space')
    check((await box.locator('.status').textContent()).includes('4 个有效位置'),'left off')
    await buttons('原例').press('Enter')
    check((await box.locator('.status').textContent()).includes('2 个变号'),'flip two')
    await snap(box,'base',width)
    await buttons('清空').click()
    check(await box.locator('select').count()===0&&(await box.textContent()).includes('没有定义'),'empty')
    await snap(box,'empty',width)
    await slot.check()
    check(await box.locator('select').count()===1&&await box.locator('.cosine').textContent()==='1.00000','one')
    await buttons('例甲').press('Space')
    await box.locator('select').selectOption('0')
    check(await box.locator('.cosine').textContent()==='-0.16039'&&await box.locator('.rise').count()===2,'cross')
    for(const size of [16,19,22]){
      const result=await box.evaluate((el,size)=>{
        document.documentElement.style.setProperty('--ev-doc-font-size',size+'px')
        const bad=[el,...el.querySelectorAll('div,span,fieldset,label,button,input,select,strong')]
          .filter(e=>e.clientWidth>2&&e.scrollWidth>e.clientWidth+1)
        return [innerWidth,document.documentElement.scrollWidth,getComputedStyle(el).fontSize,bad.map(e=>e.className||e.tagName)]
      },size)
      check(result[1]===width&&result[2]===size+'px'&&!result[3].length,[width,size,result])
      layouts.push([width,size])
    }
    await page.evaluate(()=>document.documentElement.style.removeProperty('--ev-doc-font-size'))
    await snap(box,'cross',width)
    await buttons('例乙').click()
    check(await box.locator('.rise').count()===2,'cross b')
    await buttons('全选').click()
    check(await box.locator('.cosine').textContent()==='1.00000','all')
    if(width===390){
      sweep=await box.evaluate(async(el,rows)=>{
        const inputs=[...el.querySelectorAll('input')]
        const check=(ok,why)=>{if(!ok)throw Error(JSON.stringify(why))}
        const number=e=>Number(e.textContent.replace('−','-'))
        const log={cases:0,components:0,weights:0,losses:0}
        for(const r of [{bits:'00000000'},...rows]){
          const bits=r.bits
          inputs.forEach((e,j)=>{if(e.checked!==(bits[j]==='1'))e.click()})
          await Promise.resolve()
          log.cases++
          check(inputs.map(e=>Number(e.checked)).join('')===bits,[bits,'mask'])
          const pick=el.querySelector('select')
          if(!pick){check(bits==='00000000','empty');continue}
          check(r.gradients&&pick.options.length===12,[bits,'controls'])
          for(let p=0;p<8;p++)for(let k=0;k<2;k++){
            const share=el.querySelectorAll('[data-slot="'+p+'"]')[k]
            const div=r.weights[p]?.[k][1]
            check(share.textContent.trim().endsWith(div?'1/'+div:'—'),[bits,p,k,share.textContent])
            if(div)check(Math.abs(parseFloat(share.querySelector('i').style.width)-100/div)<.001,[bits,p,'share bar'])
          }
          check(Math.abs(number(el.querySelector('.cosine'))-r.cosine)<.00000501,[bits,'angle'])
          for(const [i,loss] of r.after.entries())for(const [k,v] of loss.entries()){
            const node=el.querySelector('[data-cell="'+i+'-'+k+'"]')
            check(Math.abs(parseFloat(node.textContent.trim().match(/[0-9.]+$/)[0])-v)<5.01e-9,[bits,i,k,'loss'])
            check(node.classList.contains('rise')===(v>r.before[k]),[bits,i,k,'sign'])
            log.losses++
          }
          for(let i=0;i<12;i++){
            pick.value=String(i)
            pick.dispatchEvent(new Event('change',{bubbles:true}))
            await Promise.resolve()
            check(pick.options[i].textContent.includes('变号')===r.flip.includes(i),[bits,i,'option'])
            const g=[...el.querySelectorAll('.grad')]
            const peak=Math.max(...r.gradients.map(t=>Math.abs(t[i])))
            for(let k=0;k<2;k++){
              const pair=g[k].querySelectorAll('.reading strong')
              const strip=g[k].querySelector('.strip i')
              const value=r.gradients[k][i]
              check(Math.abs(number(pair[0])-value)<5.01e-7,[bits,i,k,'gradient'])
              const span=49*Math.abs(value)/peak
              check(Math.abs(parseFloat(strip.style.width)-span)<.0001&&
                Math.abs(parseFloat(strip.style.left)-(value<0?50-span:50))<.0001,[bits,i,k,'bar'])
              const start=number(el.querySelector('.initial'))
              check(Math.abs(number(pair[1])-(start-.01*value))<5.01e-7,[bits,i,k,'step'])
              log.components++
              log.weights++
            }
          }
        }
        return log
      },rows)
    }
    for(const [slug,targets] of checks){
      await visit(slug)
      for(const [title,body] of targets){
        const btn=main.locator('details.check-question summary').filter({hasText:title})
        check(await btn.count()===1,[slug,title])
        await btn.press('Enter')
        const result=await btn.evaluate(e=>[e.parentElement.open,e.parentElement.textContent,document.documentElement.scrollWidth])
        check(result[0]&&result[1].includes(body)&&result[2]===width,[slug,title,result[2],body])
        if(slug===paper&&title==='梯度放大四倍')await snap(btn.locator('..'),'adam',width)
        await btn.press('Space')
        check(!await btn.evaluate(e=>e.parentElement.open),[slug,'close'])
        questions.push([width,title])
      }
      if(width===390&&(slug===lab||slug===paper)){
        const a=main.locator('a[href$="/gradient-steps.zip"]')
        const [file]=await Promise.all([page.waitForEvent('download'),a.click()])
        check(!await file.failure()&&file.suggestedFilename()==='gradient-steps.zip',slug)
        await file.saveAs(work+(downloads.length?'/second.zip':'/gradient-steps.zip'))
        downloads.push(slug)
      }
    }
    for(const [from,title,to] of links){
      await visit(from)
      const link=main.getByRole('link',{name:title,exact:true,includeHidden:true})
      await link.evaluate(e=>{const block=e.closest('details');if(block)block.open=true})
      await link.click()
      await page.waitForURL(base+to)
      await main.locator('#'+to.split('#')[1]).waitFor()
      routes.push([width,from,to])
    }
    await visit('')
    await page.getByRole('button',{name:'搜索教程'}).click()
    const search=page.locator('.VPLocalSearchBox')
    await search.locator('input[type=search]').fill('一边往上走')
    const hit=search.locator('a.result').filter({hasText:'一边往上走'}).first()
    await hit.focus()
    await hit.press('Enter')
    await page.waitForURL(base+lab+'#one-weight-two-ways')
    const p=main.locator('p').filter({hasText:'五个有效位置里'}).first()
    await p.waitFor()
    await page.getByRole('button',{name:'收藏本篇',exact:true}).click()
    await p.evaluate(el=>window.scrollBy({top:el.getBoundingClientRect().top-106,behavior:'instant'}))
    await page.waitForFunction(()=>{
      const s=JSON.parse(localStorage.getItem('llm0-reading-bookmark:'+location.pathname)||'null')
      return s?.position?.heading==='one-weight-two-ways'&&s.position.tag==='P'&&Math.abs(s.scrollY-scrollY)<2
    })
    const before=(await p.boundingBox()).y
    await visit('reading')
    await page.locator('.reading-library ol a').filter({hasText:'两个进程怎样传回四个微批'}).click()
    await page.waitForFunction(y=>{
      const el=[...document.querySelectorAll('main p')].find(e=>e.textContent.includes('五个有效位置里'))
      return el&&Math.abs(el.getBoundingClientRect().y-y)<16
    },before)
    const after=(await p.boundingBox()).y
    await page.getByRole('button',{name:'已收藏',exact:true}).click()
    await page.getByRole('button',{name:'收藏本篇',exact:true}).waitFor()
    returns.push({width,before,after})
  }

  check(!errors.length,errors)
  return {sweep,layouts,questions,routes,errors,returns,downloads}
}
