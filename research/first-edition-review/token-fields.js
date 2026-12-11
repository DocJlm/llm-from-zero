async page => {
  const { base, work } = __CONFIG__
  const family = 'models/llama-history'
  const scale = 'course/13-inference-deployment/affine-quantization'
  const fusion = 'course/12-training-systems/kernel-tiles'
  const text = 'course/05-text-language/'
  const post = 'course/10-finetuning/'
  const routes = [
    [text+'unicode-and-utf8','两份 Llama 分词实现的对照',family,'same-id'],
    [text+'tokenizers-and-bpe','Llama 的特殊编号对照',family,'same-id'],
    ['papers/llama-3','对回两份分词代码',family,'two-token-counts'],
    [post+'chat-templates-and-labels','十二个输入的复查程序',family,'token-replay'],
    ['labs/llama-supervision','Llama 的消息结束与整轮结束对照',family,'same-id'],
    [post+'qlora-quantized-base','半精度乘数的例子',scale,'small-weights'],
    [scale,'四步读写练习',fusion,'write-cuts'],
    [fusion,'半精度乘数的范围检查',scale,'small-weights']
  ]
  const main=page.locator('main .vp-doc')
  const token=main.getByRole('region',{name:'对照两版 Llama 分词结果'})
  const transfer=main.getByRole('region',{name:'四步计算的读写量'})
  const multiplier=main.getByRole('region',{name:'量化乘数的精度对照'})
  const layouts=[], errors=[], tokens=[], transfers=[], scales=[]
  page.on('pageerror',error=>errors.push(error.message))
  page.on('console',m=>{if(/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  async function visit(path){
    await page.goto(base+path)
    await page.waitForFunction(()=>Boolean(document.querySelector('#app')?.__vue_app__))
  }
  async function download(label,name){
    const [file]=await Promise.all([page.waitForEvent('download'),main.getByRole('link',{name:label,exact:true}).click()])
    if(await file.failure()||file.suggestedFilename()!==name+'.zip') throw Error('wrong download')
    await file.saveAs(work+'/'+name+'.zip')
  }
  async function layout(panel, name, width){
    await panel.waitFor()
    const checks=[]
    for (const size of [16,19,22]) {
      const result=await panel.evaluate((node,size)=>{
        document.documentElement.style.setProperty('--ev-doc-font-size',size+'px')
        const overflow=[node,...node.querySelectorAll('div,label,select,strong,.piece,.number,.codes,.step-group')]
          .filter(el=>el.scrollWidth>el.clientWidth+1 && el.clientWidth>0).map(el=>el.className||el.tagName)
        return {page:document.documentElement.scrollWidth,size:getComputedStyle(node).fontSize,overflow}
      },size)
      if(result.size!==size+'px'||result.page!==width||result.overflow.length)
        throw Error(name+' width='+width+' '+JSON.stringify(result))
      checks.push(size)
    }
    await page.evaluate(()=>document.documentElement.style.removeProperty('--ev-doc-font-size'))
    return checks
  }
  async function readToken(){
    return token.evaluate(node=>{
      const ordinary=txt=>txt.replaceAll('␣',' ')
      const get=selector=>node.querySelector(selector)
      const pieces=[...node.querySelectorAll('.piece')]
      const versions=[...node.querySelectorAll('.version')].map(r=>{
        const ids=[...r.querySelectorAll('.number')].map(b=>Number(b.textContent))
        const label=r.querySelector('.label span').textContent
        if(!label.endsWith(ids.length+' 个编号')) throw Error(label)
        return {ids,special:label.includes('特殊项'),stop:r.querySelector('.stop').textContent.startsWith('命中')}
      })
      return {sample:Number(get('select').value),on:get('input').checked,text:ordinary(get('.example strong').textContent),
        versions,literal:pieces.map(el=>Number(el.querySelector('b').textContent)),
        hex:pieces.map(el=>el.querySelector('span').textContent),
        pieces:pieces.map(el=>el.querySelector('.pending')?'':ordinary(el.querySelector('strong').textContent))}
    })
  }
  async function readTransfer(){
    return transfer.evaluate(node=>{
      const states=[...node.querySelectorAll('input')].map(x=>x.checked)
      let end=0
      const groups=[...node.querySelectorAll('.step-group b')].map(el=>end+=el.textContent.split(' → ').length)
      const amounts=[...node.querySelectorAll('.amount b')].map(el=>parseInt(el.textContent,10))
      const [total,mb]=node.querySelector('.totals').textContent.match(/\d+/g).map(Number).filter((_,i)=>i!==1)
      const widths=[...node.querySelectorAll('.bar span')].map(el=>parseFloat(el.style.width))
      if (amounts.reduce((a,b)=>a+b)!==total||widths.some((w,i)=>Math.abs(w-100*amounts[i]/104)>.001))
        throw Error('wrong transfer bar')
      return {cuts:states.slice(0,3).map(Number).join(''),save:states[3],groups,amounts,total,mb}
    })
  }
  async function readScale(){
    return multiplier.evaluate(node=>{
      const nums=str=>str.split('，').map(Number)
      const paths=[...node.querySelectorAll('.path')].map(path=>{
        const m=path.querySelector('.multiplier').textContent
        return {multiplier:m.includes('∞')?'inf':Number(m),codes:[...path.querySelectorAll('.codes b')].map(e=>Number(e.textContent)),first:Number(path.querySelector('.decoded').textContent)}
      })
      const check=node.querySelector('.check').textContent.match(/精确步长 ([^ ]+) 计算，编号为 (.+)。/)
      return {power:Number(node.querySelector('select').value),values:nums(node.querySelector('.inputs b').textContent),
        step:check[1],exact:nums(check[2]),paths}
    })
  }
  for(const width of [320,390,1280]){
    const sizes={}
    await page.setViewportSize({width,height:900})
    await page.emulateMedia({reducedMotion:'reduce',colorScheme:width===320?'dark':'light'})
    for (const [path,label,to,hash] of routes){
      await visit(path)
      await main.getByRole('link',{name:label,exact:true}).click()
      await page.waitForURL(base+to+'#'+hash)
      await main.locator('#'+hash).waitFor()
      if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth))throw Error('page width '+to)
      if(path==='labs/llama-supervision'){
        const choice=token.locator('select'), allow=token.locator('input')
        await choice.selectOption('12')
        await allow.uncheck()
        sizes.token=await layout(token,'token',width)
        await choice.selectOption(width===390?'4':'9')
        await allow.check()
        await token.screenshot({path:work+'/token-'+width+'.png'})
        if(width===390){
          for(let i=1;i<=12;i++){
            await choice.selectOption(String(i))
            for(const on of [false,true]){
              await allow.setChecked(on)
              tokens.push(await readToken())
            }
          }
          await download('下载分词编号实验包','token-fields')
        }else{
          await allow.focus()
          await allow.press('Space')
          if((await readToken()).versions[1].ids.length!==7)throw Error('literal keyboard')
          await allow.press('Space')
          if((await readToken()).versions[1].ids[0]!==128008)throw Error('special keyboard')
        }
        await main.locator('summary').filter({hasText:'保留旧样本的编号'}).click()
        await main.locator('details[open]').filter({hasText:'重新解释'}).waitFor()
      }
      if(to===fusion){
        const checks=transfer.locator('input')
        for(let i=0;i<3;i++)await checks.nth(i).uncheck()
        await checks.nth(3).check()
        sizes.transfer=await layout(transfer,'transfer',width)
        if(width!==320)await checks.nth(0).check()
        await transfer.screenshot({path:work+'/transfer-'+width+'.png'})
        if(width===390){
          for(let i=0;i<8;i++){
            const bits=i.toString(2).padStart(3,'0')
            for(let k=0;k<3;k++)await checks.nth(k).setChecked(bits[k]==='1')
            for (const save of [false,true]){
              await checks.nth(3).setChecked(save)
              transfers.push(await readTransfer())
            }
          }
          await download('下载读写量和乘数练习','numeric-steps')
        }else{
          await checks.nth(1).focus()
          await checks.nth(1).press('Space')
          if((await readTransfer()).amounts[2]!==0)throw Error('extra write')
        }
      }
    }
    const power=multiplier.locator('select')
    sizes.scale=await layout(multiplier,'scale',width)
    await power.selectOption(width===390?'9':'10')
    await multiplier.screenshot({path:work+'/multiplier-'+width+'.png'})
    if(width===390){
      for(const k of [8,9,10,11]){
        await power.selectOption(String(k))
        scales.push(await readScale())
      }
    }else{
      await power.focus()
      await power.press('ArrowUp')
      if((await readScale()).paths[0].multiplier!==65024)throw Error('scale keyboard')
    }
    await main.locator('summary').filter({hasText:'能否只检验编号'}).click()
    await main.locator('details[open]').filter({hasText:'限幅时'}).waitFor()
    await visit('')
    await page.getByRole('button', { name: '搜索教程' }).click()
    const search = page.locator('.VPLocalSearchBox')
    await search.locator('input[type=search]').fill('乘数怎么反而溢出了')
    const hit = search.locator('a.result').filter({ hasText: '乘数怎么反而溢出了' }).first()
    await hit.focus()
    await hit.press('Enter')
    await page.waitForURL(base + scale + '#small-weights')
    const para = main.locator('p').filter({ hasText: '第一组的乘数为' }).first()
    await para.waitFor()
    await page.getByRole('button', { name: '收藏本篇', exact: true }).click()
    await para.evaluate(el => {
      const r = el.getBoundingClientRect()
      window.scrollBy({ top: r.top + r.height * .25 - 128, behavior: 'instant' })
    })
    await page.waitForFunction(() => {
      const s = JSON.parse(localStorage.getItem('llm0-reading-bookmark:' + location.pathname) || 'null')
      return s?.position?.heading === 'small-weights' && s.position.tag === 'P' && Math.abs(s.scrollY - scrollY) < 2
    })
    const before = (await para.boundingBox()).y
    await visit('reading')
    const library = page.locator('.reading-library')
    await library.locator('ol a').filter({ hasText: '把一个数存成4位' }).click()
    await page.waitForFunction(y => {
      const p = [...document.querySelectorAll('main p')].find(el => el.textContent.includes('第一组的乘数为'))
      return p && Math.abs(p.getBoundingClientRect().y - y) < 16
    }, before)
    const after = (await para.boundingBox()).y
    await page.getByRole('button', { name: '已收藏', exact: true }).click()
    await page.getByRole('button', { name: '收藏本篇', exact: true }).waitFor()
    layouts.push({ width, sizes, before, after })
  }
  if (errors.length) throw Error(JSON.stringify(errors))
  return { routes, tokens, transfers, scales, layouts, errors }
}
