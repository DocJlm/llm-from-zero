async page=>{
  const {entry,guide,width,shots,work,rng,summary,distributions,theme}=__CONFIG__
  const errors=[],captures=[],files=[],observations=[]
  const eq=(actual,expected,label)=>{
    if(JSON.stringify(actual)!==JSON.stringify(expected))throw Error(label+' '+JSON.stringify([actual,expected]))
  }
  page.on('pageerror',e=>errors.push(String(e)))
  page.on('console',m=>{if(/hydration.*mismatch/i.test(m.text())) errors.push(m.text())})
  const viewport=height=>page.setViewportSize({width,height})
  await page.emulateMedia({colorScheme:theme,reducedMotion:'reduce'})
  await viewport(900)
  await page.goto(entry,{waitUntil:'load'})
  await page.locator('#missing-condition').waitFor()
  await page.evaluate(()=>document.fonts.ready.then(()=>true))
  eq(await page.locator('html').evaluate(el=>el.classList.contains('dark')),theme==='dark','theme')
  const fit=async()=>{
    const scroll=await page.evaluate(()=>document.documentElement.scrollWidth)
    if(scroll>width)throw Error('page too wide '+scroll)
  }
  const box=page.locator('.missing-condition')
  const snap=async label=>{
    const name=label+'-'+width+'.png'
    await viewport(1700)
    await box.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
    await box.screenshot({path:shots+'/'+name,animations:'disabled'})
    await viewport(900)
    captures.push(name)
  }
  const choose=async(lab,...choices)=>{
    for(let i=0;i<choices.length;i++)await lab.locator('select').nth(i).selectOption(choices[i])
  }
  await fit()
  const q8=box.getByRole('button',{name:'Q8 成功',exact:true})
  const reset=()=>box.locator('.reset').click()
  const preset=name=>box.getByRole('button',{name,exact:true}).click()
  const answers=()=>box.locator('.result .line b').allTextContents()
  eq(await answers(),['I = 0','I = −1/6'],'defaults')
  await snap('six')
  await q8.focus()
  await page.keyboard.press('Space')
  eq(await box.getAttribute('data-answer'),'11001110','keyboard')
  await preset('六题乙')
  eq(await answers(),['I = 0','I = 0'],'moved two')
  await choose(box,'01')
  eq(await box.getAttribute('data-answer'),'11111100','retained bits')
  await preset('全成功')
  eq(await answers(),['I = −1/4','I = −1/3'],'negative coefficient')
  await snap('minus')
  await box.locator('summary').click()
  await fit()
  const tight=await box.locator('button,select').evaluateAll(nodes=>nodes.filter(n=>
    n.offsetWidth<40||n.offsetHeight<40||n.scrollWidth>n.clientWidth+2).map(n=>n.textContent))
  eq(tight,[],'control dimensions')
  for(const key of ['00','10','01','11']){
    await choose(box,key)
    await preset('全失败')
    const reference=distributions[key]
    const checked=await box.evaluate(async (el,{key,reference})=>{
      const assert=(pass,name)=>{if(!pass)throw Error(key+' '+name)}
      const frac=(str,d)=>{
        const [n,q='1']=str.replace('−','-').split('/')
        return Number(n)*(d/Number(q))
      }
      const buttons=[...el.querySelectorAll('.ballot button')]
      const panels=[...el.querySelectorAll('.result')]
      const tables=[...el.querySelectorAll('details dl')]
      const bits=new Set()
      const counts=[{},{}]
      assert(buttons.length===8&&panels.length===2&&tables.length===2,'dimensions')
      const points=tables.map((table,j)=>{
        const rule=reference[j?'parent':'question']
        const rows=[...table.children].map(row=>[
          row.querySelector('dt').textContent.slice(4).replace('−','-'),
          parseInt(row.querySelector('dd').textContent)
        ])
        assert(rows.length===Object.keys(rule.counts).length&&rows.every(([s,n])=>rule.counts[s]===n),'table counts')
        assert(rows[0][0]===rule.minimum&&rows.at(-1)[0]===rule.maximum,'bounds')
        const bars=[...panels[j].querySelectorAll('.plot div')]
        const max=Math.max(...rows.map(r=>r[1]))
        assert(bars.length===rows.length&&bars.every((bar,i)=>
          bar.classList.contains('origin')===(rows[i][0]==='0')&&
          Math.abs(parseFloat(bar.firstElementChild.style.height)-100*rows[i][1]/max)<0.001),'bars')
        return rows
      })
      // A Gray-code sweep needs only one bit change per consecutive answer.
      for(let n=0;n<256;n++){
        const code=(n^(n>>1)).toString(2).padStart(8,'0')
        if(n>0){
          const i=7-Math.log2(n&-n)
          buttons[i].click()
          await Promise.resolve()
        }
        assert(el.dataset.hidden===key&&el.dataset.answer===code,'state '+code)
        assert(buttons.every((b,i)=>b.getAttribute('aria-pressed')===String(code[i]==='1')),'pressed '+code)
        bits.add(code)
        const u=code.slice(0,4).split('1').length-1
        const v=code.slice(4).split('1').length-1
        for(let j=0;j<2;j++){
          const p=panels[j]
          const initial=j?[6,9,7,11]:[4,5,5,7]
          const score=j?2*u+v:u+v
          const denominator=j?12:8
          initial[['00','10','01','11'].indexOf(key)]=score
          const [a,b,c,d]=initial
          const shown=p.querySelector('.line b').textContent.slice(4).replace('−','-')
          const rule=reference[j?'parent':'question']
          assert(frac(shown,denominator)===(d-c)-(b-a),'contrast '+code)
          assert(p.querySelector('.line span').textContent===score+' / '+denominator+(j?' 票':' 题'),'votes')
          const selected=[...p.querySelectorAll('.plot div')].map((bar,i)=>bar.classList.contains('selected')?i:-1).filter(i=>i>=0)
          assert(selected.length===1&&points[j][selected[0]][0]===shown,'selected bar')
          assert(tables[j].querySelector('.picked dt').textContent===p.querySelector('.line b').textContent,'picked row')
          const numbers=p.querySelector('p').textContent.match(/\d+/g).map(Number)
          assert(numbers[0]===rule.counts[shown]&&numbers[1]===rule.zero,'counts')
          counts[j][shown]=(counts[j][shown]||0)+1
        }
      }
      assert(bits.size===256,'not exhaustive')
      return counts
    },{key,reference})
    for(const [i,mode] of ['question','parent'].entries()){
      const sorted=o=>Object.entries(o).sort()
      eq(sorted(checked[i]),sorted(reference[mode].counts),key+mode)
    }
    observations.push({hidden:key,vectors:256})
  }
  await box.locator('summary').click()
  await reset()
  eq(await box.getAttribute('data-hidden'),'11','condition reset')
  eq(await box.getAttribute('data-answer'),'11001111','vector reset')
  const original=page.locator('[data-comparison-mode=factorial]')
  for(const mode of ['question','parent'])for(const factor of ['a','b']){
    await choose(original,mode,factor)
    const x=summary[mode].contrasts
    const suffix=factor==='a'?'b':'a'
    eq(await original.locator('.cc-conditional strong').allTextContents(),
       [0,1].map(i=>x[factor+'_at_'+suffix+i]),'conditional')
    eq(await original.locator('.cc-metrics dd').allTextContents(),[x[factor+'_balanced_average'],
      x.interaction_difference_of_differences,x.joint_vs_base,x.sum_of_full_model_drops],'factorial')
    await fit()
  }
  const rnd=page.locator('[data-comparison-mode=rng]')
  for(const type of ['shared','separate'])for(const n of [2,3]){
    await choose(rnd,type,String(n))
    const draws=rng[type+(n===2?'_two_draws':'_three_draws')]
    eq(await rnd.locator('.cc-stream code').allTextContents(),
      [...draws.initialization_draws,...draws.augmentation_draws].map(String),'draws')
    eq(await rnd.locator('.cc-verdict strong').textContent(),type==='shared'&&n===3?'后段三数改变':'后段三数相同','same')
    await fit()
  }
  await page.locator('a[href$="controlled-comparisons#missing-reader"]').first().click()
  await page.waitForURL(guide)
  await page.locator('#missing-reader').waitFor()
  await fit()
  for(const name of ['controlled-comparisons-v1.zip','missing-condition.zip']){
    const link=page.locator('a[href$="/'+name+'"]').first()
    const [dl]=await Promise.all([page.waitForEvent('download'),link.click()])
    eq(dl.suggestedFilename(),name,'file')
    await dl.saveAs(work+'/'+name)
    files.push(name)
  }
  await page.locator('a[href$="designing-controlled-comparisons#missing-condition"]').first().click()
  await page.waitForURL(entry)
  await box.waitFor()
  await fit()
  return {width,theme,captures,files,errors,observations}
}
