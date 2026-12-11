async page => {
  const {base,work,view}=__CONFIG__
  const main=page.locator('main .vp-doc')
  const family='models/deepseek-r1', r1='papers/deepseek-r1', chart='papers/chartqa', o1='papers/o1-learning-to-reason'
  const vision='models/claude-vision', original='models/openai-reasoning', shelf='labs/shelf-chart'
  const debugging='course/02-computer-python/exceptions-and-debugging'
  const routes=[
    ['course/10-finetuning/learning-from-a-teacher','两份 R1 分词器的交接练习',family,'copy-the-ids'],
    [family,'原始论文两张表的带读',r1,'two-32b-rows'],
    ['course/11-reinforcement/test-time-compute','四十张错票的练习',r1,'forty-wrong'],
    ['course/11-reinforcement/test-time-compute','五个槽位的四签对照',o1,'tie-order'],
    [o1,'分配四十张错票',r1,'forty-wrong'],
    ['course/16-multimodal/visual-evidence-evaluation','按问题和按图计分',chart,'one-chart-one-vote'],
    [shelf,'ChartQA 的三种分母',chart,'one-chart-one-vote'],
    [vision,'ChartQA 的五行练习',chart,'identical-rows']
  ]
  const layouts=[],errors=[],downloads=[],returns=[],questions=[]
  let masks=[],transfers=[],votes=[],units=[]
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  function check(value,why){if(!value)throw Error(JSON.stringify(why))}
  async function visit(slug){
    await page.goto(base+slug)
    await page.waitForFunction(()=>Boolean(document.querySelector('#app')?.__vue_app__))
  }
  async function openAnswers(slug,count){
    const list=main.locator('details.check-question')
    check(await list.count()===count,slug+' summaries')
    for(let i=0;i<count;i++){
      const block=list.nth(i),btn=block.locator('summary')
      await btn.focus()
      await btn.press('Enter')
      check(await block.evaluate(e=>e.open&&e.textContent.length>50&&document.documentElement.scrollWidth<=innerWidth),
            slug+' open '+i)
      await btn.press('Space')
      check(!(await block.evaluate(e=>e.open)),slug+' close '+i)
    }
    questions.push([slug,count])
  }
  async function take(slug){
    const link=main.getByRole('link',{name:'计分与编号复算包',exact:true})
    const [dl]=await Promise.all([page.waitForEvent('download'),link.click()])
    check(!await dl.failure()&&dl.suggestedFilename()==='answer-units.zip',slug+' download')
    await dl.saveAs(work+'/'+(downloads.length===0?'answer-units':slug.split('/')[1])+'.zip')
    downloads.push(slug)
  }
  async function layout(region,name,width){
    for(const size of [16,19,22]){
      const result=await region.evaluate((node,size)=>{
        document.documentElement.style.setProperty('--ev-doc-font-size',size+'px')
        const rect=node.getBoundingClientRect()
        const bad=[node,...node.querySelectorAll('div,b,button,label,input,table,select,th,td')]
          .filter(el=>el.clientWidth>0&&el.scrollWidth>el.clientWidth+1)
          .map(el=>el.className||el.tagName)
        return {size:getComputedStyle(node).fontSize,width:document.documentElement.scrollWidth,
                inside:rect.left>=-1&&rect.right<=innerWidth+1,bad}
      },size)
      check(result.size===size+'px'&&result.width===width&&result.inside&&!result.bad.length,[width,size,name,result])
      layouts.push([name,width,size])
    }
    await page.evaluate(()=>document.documentElement.style.removeProperty('--ev-doc-font-size'))
    await page.setViewportSize({width,height:1600})
    await region.evaluate(node=>window.scrollBy({top:node.getBoundingClientRect().top-140,behavior:'instant'}))
    await region.screenshot({path:work+'/'+name+'-'+width+'.png'})
    await page.setViewportSize({width,height:900})
  }
  const section=name=>main.getByRole('region',{name})
  for(const width of [320,390,1280]){
    await page.setViewportSize({width,height:900})
    await page.emulateMedia({reducedMotion:'reduce',colorScheme:width===320?'dark':'light'})
    for(const [from,label,to,hash] of routes){
      await visit(from)
      if(from===shelf||from===vision)await main.locator('details').filter({hasText:label}).locator('summary').click()
      await main.getByRole('link',{name:label,exact:true}).click()
      await page.waitForURL(base+to+'#'+hash)
      await main.locator('#'+hash).waitFor()
      check(await page.evaluate(()=>document.documentElement.scrollWidth===innerWidth),from+' width '+width)
    }
    const weights=section('同一份答卷的三种平均')
    if(width===390){
      units=await weights.evaluate(async node=>{
        const result=[]
        const inputs=[...node.querySelectorAll('input')]
        for(let mask=0;mask<32;mask++){
          for(const [i,el] of inputs.entries()){
            if(el.checked!==Boolean(mask&(1<<i))){
              el.click()
              await Promise.resolve()
            }
          }
          if(inputs.some((el,i)=>el.checked!==Boolean(mask&(1<<i))))throw Error('wrong selection '+mask)
          const read=[...node.querySelectorAll('.score')].map(row=>({
            key:row.dataset.unit,
            ratio:row.querySelector('.figures span').textContent.replaceAll(',','').split(' / ').map(Number),
            rate:parseFloat(row.querySelector('b').textContent),
            bar:parseFloat(row.querySelector('.track div').style.width)
          }))
          result.push([mask,read])
        }
        return result
      })
      await take(chart)
    }
    await weights.getByRole('button',{name:'仅一行'}).press('Enter')
    await weights.getByRole('button',{name:'反选'}).press('Space')
    check((await weights.locator('.result').textContent()).includes('低')&&
          (await weights.locator('.result b').textContent())==='18.05','complement')
    await weights.getByRole('button',{name:width===390?'仅五行':'仅一行'}).click()
    await layout(weights,'weight',width)
    await openAnswers(chart,3)
    await visit(family+'#copy-the-ids')
    const strings=section('交换分词编号与文字')
    const select=strings.locator('select')
    if(width===390){
      transfers=await strings.evaluate(async (node,rows)=>{
        const inputs=[...node.querySelectorAll('select')]
        const change=(el,v)=>{el.value=String(v);el.dispatchEvent(new Event('change',{bubbles:true}))}
        const out=[]
        const ids=which=>[...node.querySelectorAll(which+' .tokens b')].map(e=>Number(e.textContent))
        for (const [i,row] of rows.entries()){
          for(const src of Object.keys(row.versions))for(const dest of Object.keys(row.versions)){
            change(inputs[0],i);change(inputs[1],src);change(inputs[2],dest)
            await Promise.resolve()
            const under=row.versions[src].decode[dest]
            const txt=row.versions[src].decode[src].text
            const asText=rows.find(r=>r.input===txt).versions[dest]
            const first=node.querySelector('.result .raw, .result .missing').textContent
            const reread=node.querySelector('.again').textContent
            if((under.missing.length?!first.includes(under.missing.join('、')):first!==JSON.stringify(under.text))
               || reread!=='再读回 '+JSON.stringify(asText.decode[dest].text)
               || String(ids('.source'))!==String(row.versions[src].ids)||String(ids('.second'))!==String(asText.ids))
              throw Error(JSON.stringify({i,src,dest,first,reread}))
            out.push([i,src,dest,under.missing.length])
          }
        }
        return out
      },view.tokens.rows)
      await take(family)
    }
    await select.nth(0).selectOption('4')
    await select.nth(1).selectOption('teacher')
    await select.nth(2).selectOption('student')
    await strings.getByRole('button',{name:'对调'}).press('Enter')
    check((await strings.locator('.missing').textContent()).includes('151643'),'missing')
    if(width!==390){
      await strings.getByRole('button',{name:'对调'}).click()
      await select.nth(0).selectOption('0')
    }
    await layout(strings,'tokens',width)
    await openAnswers(family,4)
    await visit(r1+'#forty-wrong')
    const tally=section('六十四份回答的共识')
    if(width===390){
      votes=await tally.evaluate(async node=>{
        const input=node.querySelector('input')
        const result=[]
        for(let n=0;n<=40;n++){
          input.value=String(n);input.dispatchEvent(new Event('input',{bubbles:true}))
          await Promise.resolve()
          result.push([[...node.querySelectorAll('.choice b')].map(x=>parseInt(x.textContent)),
            [...node.querySelectorAll('.rail i')].map(x=>parseFloat(x.style.width)),
            node.querySelector('.result span').textContent])
        }
        return result
      })
    }
    await tally.getByRole('button',{name:'乙得 24 票'}).click()
    check((await tally.locator('.result span').textContent()).includes('并列'),'tie')
    if(width!==320){
      await tally.locator('input').press('ArrowLeft')
      check((await tally.locator('.result span').textContent()).includes('答对'),'threshold')
    }
    await layout(tally,'vote',width)
    await openAnswers(r1,3)
    await visit(o1+'#four-ballots')
    const ballots=section('四题四答计分')
    if(width===390){
      masks=await ballots.evaluate(async node=>{
        const inputs=[...node.querySelectorAll('input')]
        const out=[]
        const seen=new Set()
        for(let a=0;a<=4;a++)for(let b=a;b<=4;b++)for(let c=b;c<=4;c++)for(let d=c;d<=4;d++){
          const sizes=[a,b,c,d],key=[a+b+c+d,sizes.filter(x=>x>0).length,sizes.filter(x=>x===4).length]
          if(seen.has(String(key)))continue
          seen.add(String(key))
          inputs.forEach((el,i)=>{if(el.checked!==(i%4<sizes[Math.floor(i/4)]))el.click()})
          await Promise.resolve()
          const got=[...node.querySelectorAll('dd')].map(e=>parseInt(e.textContent))
          if(String(got)!==String(key))throw Error('mask toggle '+String(key)+' '+String(got))
          out.push([...got,...[...node.querySelectorAll('.bounds strong')].map(e=>Number(e.textContent))])
        }
        return out
      })
      await take(o1)
    }
    await ballots.getByRole('button',{name:'每题各对两次'}).press('Space')
    check((await ballots.locator('.bounds strong').last().textContent())==='9744','spread')
    if(width!==390)await ballots.getByRole('button',{name:'正确集中在两题'}).click()
    await layout(ballots,'ballots',width)
    await openAnswers(o1,3)
    for(const [slug,count] of [[original,2],[vision,2],[shelf,1]]){
      await visit(slug)
      await openAnswers(slug,count)
    }
    await visit(debugging+'#type-or-count')
    const lesson=main.locator('details').filter({hasText:'先检查空清单'})
    await lesson.locator('summary').press('Enter')
    check((await lesson.locator('pre').textContent()).includes('pages(9) == 3'),'pages exercise')
    await visit('')
    await page.getByRole('button',{name:'搜索教程'}).click()
    const search=page.locator('.VPLocalSearchBox')
    await search.locator('input[type=search]').fill('只换平票规则')
    const hit=search.locator('a.result').filter({hasText:'哪两组会改判'}).first()
    await hit.focus()
    await hit.press('Enter')
    await page.waitForURL(base+o1+'#tie-order')
    const p=main.locator('p').filter({hasText:'每次抽完把签放回去'}).first()
    await p.waitFor()
    await page.getByRole('button',{name:'收藏本篇',exact:true}).click()
    await p.evaluate(el=>{
      const r=el.getBoundingClientRect()
      window.scrollBy({top:r.top+Math.min(r.height*.25,80)-128,behavior:'instant'})
    })
    await page.waitForFunction(()=>{
      const s=JSON.parse(localStorage.getItem('llm0-reading-bookmark:'+location.pathname)||'null')
      return s?.position?.heading==='tie-order'&&s.position.tag==='P'&&Math.abs(s.scrollY-scrollY)<2
    })
    const before=(await p.boundingBox()).y
    await visit('reading')
    await page.locator('.reading-library ol a').filter({hasText:'十五道题怎么会答对'}).click()
    await page.waitForFunction(y=>{
      const el=[...document.querySelectorAll('main p')].find(e=>e.textContent.includes('每次抽完把签放回去'))
      return el&&Math.abs(el.getBoundingClientRect().y-y)<16
    },before)
    const after=(await p.boundingBox()).y
    await page.getByRole('button',{name:'已收藏',exact:true}).click()
    await page.getByRole('button',{name:'收藏本篇',exact:true}).waitFor()
    returns.push({width,before,after})
  }
  check(errors.length===0,errors)
  return {routes,masks,transfers,votes,units,questions,layouts,returns,downloads,errors}
}
