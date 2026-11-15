async page => {
  const url = 'http://127.0.0.1:4267/llm-from-zero/zh-cn/course/16-multimodal/image-diffusion'
  const conditions = [], tables = [], screens = [], errors = []
  page.on('pageerror', err => errors.push(err.message))
  const panel = page.locator('.denoise-lab')
  const select = name => panel.getByRole('combobox', { name: new RegExp('^' + name) })
  for (const width of [390,1280]) {
    await page.setViewportSize({ width, height: 850 })
    await page.goto(url)
    await panel.locator('canvas').waitFor()
    if (width === 390) {
      for (const [label, name] of [['八峰去噪网络实验包','denoising-points'], ['条纹去噪网络实验包','denoising-stripes'], ['权重和图集核验包','cifar-diffusion-assets']]) {
        const [download] = await Promise.all([page.waitForEvent('download'), page.getByRole('link',{name:label,exact:true}).click()])
        await download.saveAs(ARTIFACT_DIR + '/' + name + '.zip')
      }
    }
    for (const task of ['B2','B1']) {
      await select('生成任务').selectOption(task)
      for (const model of ['101','202','303','initial']) {
        await select('模型权重').selectOption(model)
        if (model !== 'initial') {
          const scores = panel.locator('.scores')
          if (!(await scores.evaluate(el => el.open))) await scores.locator('summary').click()
          for (const split of ['dev','test']) {
            await select('评价划分').selectOption(split)
            const cells = await scores.locator('tbody tr').evaluateAll(rows => rows.map(r=>Array.from(r.cells,c=>c.textContent)))
            tables.push({width,task,model,split,cells})
          }
        } else if (await panel.locator('.scores').count() || !(await select('采样方式').isDisabled()) || !(await select('采样种子').isDisabled())) {
          throw Error('Unexpected initial-model controls')
        }
        for (const sampler of model === 'initial' ? ['ddim64'] : ['ddpm256','ddim64','ddim16']) {
          if (model !== 'initial') await select('采样方式').selectOption(sampler)
          for (const seed of model === 'initial' ? [11] : [11,22]) {
            if (model !== 'initial') await select('采样种子').selectOption(String(seed))
            const id = model === 'initial' ? 'B05-'+task : ['B03',task,model,sampler,seed].join('-')
            const canvas = panel.locator('canvas[data-job="'+id+'"]')
            await canvas.waitFor()
            const slots = []
            const slider = panel.getByRole('slider',{name:'样本槽位'})
            for (const pos of [0,task === 'B1' ? 71 : 5,Number(await slider.getAttribute('max'))]) {
              if (pos === 0) await slider.press('Home')
              else if (pos === Number(await slider.getAttribute('max'))) await slider.press('End')
              else await slider.evaluate((el,i)=>{el.value=String(i);el.dispatchEvent(new Event('input',{bubbles:true}))},pos)
              await page.waitForFunction(i => document.querySelector('.example label')?.textContent.includes('样本槽位 '+i), pos)
              const detail = await panel.locator('.detail').innerText()
              let hash
              if (task === 'B2') {
                hash = await canvas.evaluate(async el => {
                  const pixels=el.getContext('2d').getImageData(0,0,16,16).data
                  const gray=new Uint8Array(256)
                  for(let i=0;i<256;i++){
                    gray[i]=pixels[4*i]
                    if(gray[i]!==pixels[4*i+1] || gray[i]!==pixels[4*i+2] || pixels[4*i+3]!==255)throw Error('not grayscale')
                  }
                  const h=new Uint8Array(await crypto.subtle.digest('SHA-256',gray))
                  return Array.from(h,v=>v.toString(16).padStart(2,'0')).join('')
                })
              }
              slots.push({pos,detail,hash})
            }
            let gallery
            if(task==='B2'){
              const fold=panel.locator('.gallery')
              if(!(await fold.evaluate(el=>el.open)))await fold.locator('summary').click()
              gallery=await fold.locator('img').evaluate(async el=>{await el.decode();return [el.naturalWidth,el.naturalHeight]})
            }
            const overflow=await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1)
            if(overflow)throw Error('Page overflow '+id+' '+width)
            conditions.push({width,id,totals:await panel.locator('.totals').innerText(),slots,gallery})
          }
        }
      }
    }
    const curve=await page.locator('img[src$="/B2-training.png"]').evaluate(async el=>{await el.decode();return [el.naturalWidth,el.naturalHeight]})
    const next=page.locator('.pager-link.next')
    await next.click()
    await page.waitForFunction(()=>document.querySelector('#app')?.__vue_app__?.config.globalProperties.$frontmatter.order===1613)
    screens.push({width,curve,next:page.url()})
  }
  if(errors.length)throw Error(JSON.stringify(errors))
  return {conditions,tables,screens,errors}
}
