async (page) => {
  const report={passed:false,checks:[],stage:'load',errors:[],scope:'local six-widget fixture; no formal page or model execution'}
  page.on('pageerror',error=>report.errors.push(String(error)))
  const assert=(ok,message)=>{if(!ok)throw new Error(message)}
  const close=(a,b)=>assert(Math.abs(a-b)<1e-10,`${a} != ${b}`)
  const root=mode=>page.locator(`[data-video-generation-mode="${mode}"]`)
  async function record(mode){const section=root(mode);const details=section.locator('details.raw');if(!(await details.getAttribute('open')!==null))await details.locator('summary').click();return JSON.parse(await details.locator('pre').innerText())}
  async function reset(mode){await root(mode).getByRole('button',{name:'复位本例',exact:true}).click()}
  async function key(mode,label,key){const slider=root(mode).getByRole('slider',{name:label});await slider.focus();await slider.press(key)}
  try{
    await page.reload();await page.getByRole('heading',{name:'每帧都对，整段为什么仍会跳动',exact:true}).waitFor()
    assert(await page.locator('[data-video-generation-mode]').count()===6,'six widgets')
    report.identifiers=await page.evaluate(()=>{const ids=[...document.querySelectorAll('[id]')].map(e=>e.id);const inputs=[...document.querySelectorAll('.vg-lab input,.vg-lab select')];return {ids:ids.length,unique:new Set(ids).size,unlabelled:inputs.filter(e=>!e.labels?.length).length}})
    assert(report.identifiers.ids===report.identifiers.unique && report.identifiers.unlabelled===0,'unique IDs and all labels')
    report.stage='defaults'
    const defaults={};for(const mode of ['joint','clocks','cost','latent','condition','denominator'])defaults[mode]=(await record(mode)).result
    close(defaults.joint.valid_probability,1/8);assert(defaults.cost.full_slots===576,'attention anchor')
    assert(defaults.latent.output_frames===49,'49 frames');close(defaults.condition.exact_conditional_mean,135/481)
    close(defaults.denominator.subject_score,3/8);report.checks.push('six default displayed records and labelled unique IDs')
    report.stage='joint'
    await root('joint').getByRole('combobox',{name:'偏移怎样抽取',exact:true}).selectOption('shared')
    close((await record('joint')).result.valid_probability,1)
    await root('joint').getByRole('combobox',{name:'观察一条轨迹',exact:true}).selectOption('5')
    assert((await record('joint')).result.displayed.weight===0,'zero probability trajectory remains labelled')
    await key('joint',/偏移\+1的概率/,'Home')
    assert((await record('joint')).result.positive_weight_trajectories===1,'p0 degeneracy')
    await reset('joint');close((await record('joint')).result.valid_probability,1/8)
    report.checks.push('joint policy, zero-weight trajectory, keyboard endpoint and reset')
    report.stage='clocks'
    await root('clocks').getByRole('combobox',{name:'整段噪声状态',exact:true}).selectOption('1')
    await root('clocks').getByRole('combobox',{name:'播放帧率',exact:true}).selectOption('8')
    await key('clocks',/相关程度/,'End')
    const clock=(await record('clocks')).result;close(clock.state[1],.4);close(clock.media_seconds[3],.375);assert(clock.adjacent_difference_variance===0,'shared noise difference')
    await reset('clocks');report.checks.push('noise state separate from media clock and correlation endpoint')
    report.stage='cost'
    await key('cost',/^帧数 F/,'End');await key('cost',/同一视频的时间槽/,'End');await key('cost',/独立图片数/,'Home')
    const cost=(await record('cost')).result;assert(cost.full_slots===9216 && cost.allowed===36,'cost and mask changes')
    assert(cost.mixed.every(v=>v===3.5),'zero-image mask output');await reset('cost')
    report.checks.push('attention size and no-independent-image mask boundary via keyboard')
    report.stage='latent'
    await root('latent').getByRole('checkbox',{name:'加入I2V图像条件通道',exact:true}).check()
    await root('latent').getByRole('checkbox',{name:'合并CFG两分支batch',exact:true}).uncheck()
    await root('latent').getByRole('checkbox',{name:'故意错误：每一块都按首块规则处理',exact:true}).check()
    let latent=(await record('latent')).result;assert(latent.output_frames===34 && latent.patch_weight[1]===32 && latent.network_batch===1 && latent.joint_tokens===17776,'latent policies')
    await root('latent').getByRole('combobox',{name:'潜时间位置',exact:true}).selectOption('9')
    await root('latent').getByRole('checkbox',{name:'故意错误：每一块都按首块规则处理',exact:true}).uncheck()
    assert((await record('latent')).result.output_frames===33,'shorter latent');await reset('latent')
    report.checks.push('I2V channels, CFG batch and deliberate reset-count error')
    report.stage='condition'
    await root('condition').getByRole('checkbox',{name:/故意切断重建/}).check()
    close((await record('condition')).result.reconstruction_mean,0)
    await root('condition').getByRole('checkbox',{name:/故意切断重建/}).uncheck()
    await key('condition',/数据相关/,'Home');assert((await record('condition')).result.exact_conditional_mean<0,'negative correlation')
    await key('condition',/已知干净/,'Home');assert((await record('condition')).result.exact_conditional_mean>0,'negative known input')
    await key('condition',/信号系数/,'End');assert(Number.isFinite((await record('condition')).result.exact_conditional_mean),'finite near high alpha')
    await reset('condition');close((await record('condition')).result.reconstruction_mean,2160/13321)
    report.checks.push('conditional signs, detach and finite high-signal boundary')
    report.stage='denominator'
    await root('denominator').getByRole('combobox',{name:'主体一致性汇总',exact:true}).selectOption('videos');close((await record('denominator')).result.subject_score,7/12)
    await key('denominator',/可用目标描述帧/,'Home');await key('denominator',/^有效返回/,'Home')
    const empty=await record('denominator');assert(empty.input.red===0 && empty.input.success===0,'dependent controls clamp')
    assert(empty.result.color_conditional===null && empty.result.returned_success===null && empty.result.planned_success===0,'empty denominator status')
    assert(await root('denominator').getByRole('slider',{name:/其中有红球证据/}).isDisabled(),'red disabled')
    assert(await root('denominator').getByRole('slider',{name:/其中满足任务/}).isDisabled(),'task success disabled')
    await reset('denominator');report.checks.push('aggregation and both zero-coverage denominators without NaN or fictitious success')
    report.stage='clipboard'
    await page.context().grantPermissions(['clipboard-read','clipboard-write'],{origin:'http://127.0.0.1:5184'})
    await root('denominator').getByRole('button',{name:'复制当前记录',exact:true}).click()
    await root('denominator').getByRole('status').filter({hasText:'已复制当前记录'}).waitFor()
    const clipboard=JSON.parse(await page.evaluate(()=>navigator.clipboard.readText()));close(clipboard.result.planned_success,.625)
    await page.evaluate(()=>{window.__vgOriginalWrite=navigator.clipboard.writeText;navigator.clipboard.writeText=()=>Promise.reject(new Error('intentional clipboard denial test'))})
    await root('denominator').getByRole('button',{name:'复制当前记录',exact:true}).click()
    await root('denominator').getByRole('status').filter({hasText:'手动复制'}).waitFor()
    await page.evaluate(()=>{navigator.clipboard.writeText=window.__vgOriginalWrite;delete window.__vgOriginalWrite})
    report.checks.push('actual clipboard record and simulated denied-write manual fallback')
    report.stage='worked-answers'
    const answers=page.getByText('展开完整解答',{exact:true});assert(await answers.count()===6,'six answer summaries')
    for(const answer of await answers.all())await answer.click()
    report.answers=await page.evaluate(()=>({expanded:[...document.querySelectorAll('details:not(.raw)')].filter(e=>e.open).length,math:document.querySelectorAll('.katex').length,mathErrors:document.querySelectorAll('.katex-error').length}))
    assert(report.answers.expanded===6 && report.answers.mathErrors===0 && report.answers.math>90,'answers and math visible')
    for(const answer of await answers.all())await answer.click()
    for(const mode of ['joint','clocks','cost','latent','condition','denominator']){
      await reset(mode);const details=root(mode).locator('details.raw');if(await details.getAttribute('open')!==null)await details.locator('summary').click()
    }
    assert(report.errors.length===0,'no browser page errors')
    report.passed=true;report.stage='complete'
  }catch(error){report.error=String(error.stack)}
  return report
}
