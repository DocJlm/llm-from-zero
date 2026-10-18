async (page) => {
  const report={passed:false,checks:[],errors:[],stage:'load',scope:'local fixture only; real controls and clipboard; no model calls'}
  page.on('pageerror',error=>report.errors.push(String(error)))
  const assert=(ok,msg)=>{if(!ok)throw new Error(msg)},close=(a,b)=>assert(Math.abs(a-b)<1e-10,a+' != '+b)
  const root=mode=>page.locator('[data-unified-mode="'+mode+'"]')
  async function record(mode){const raw=root(mode).locator('details.raw');if(await raw.getAttribute('open')===null)await raw.locator('summary').click();return JSON.parse(await raw.locator('pre').innerText())}
  async function reset(mode){await root(mode).getByRole('button',{name:'复位本例',exact:true}).click()}
  async function key(mode,label,value){const slider=root(mode).getByRole('slider',{name:label});await slider.focus();await slider.press(value)}
  async function select(mode,label,value){await root(mode).getByRole('combobox',{name:label,exact:true}).selectOption(value)}
  const modes=['representation','vocabulary','attention','sampling','reduction','evaluation']
  try{
    await page.reload();await page.getByRole('heading',{name:'同一个表示，能找回哪一张原图',exact:true}).waitFor()
    assert(await page.locator('[data-unified-mode]').count()===6,'six components')
    report.identifiers=await page.evaluate(()=>{
      const ids=Array.from(document.querySelectorAll('[id]')).map(e=>e.id)
      const controls=Array.from(document.querySelectorAll('.um-lab input,.um-lab select'))
      return {ids:ids.length,unique:new Set(ids).size,unlabelled:controls.filter(e=>!e.labels?.length).length,
        missing_region_labels:Array.from(document.querySelectorAll('.um-lab')).filter(e=>!document.getElementById(e.getAttribute('aria-labelledby'))).length}
    })
    assert(report.identifiers.ids===report.identifiers.unique&&report.identifiers.unlabelled===0&&report.identifiers.missing_region_labels===0,'IDs and labels')
    report.stage='defaults';report.defaults={}
    for(const mode of modes)report.defaults[mode]=(await record(mode)).result
    close(report.defaults.representation.expected_MSE,.75);close(report.defaults.vocabulary.target_probability,.3)
    assert(report.defaults.attention.allowed===93,'mask93');close(report.defaults.sampling.class_probabilities[0],16/17)
    close(report.defaults.reduction.active_gradient,0);close(report.defaults.evaluation.joint,0)
    report.checks.push('six default rendered records, all controls labelled and unique heading IDs')
    report.stage='representation'
    await select('representation','怎样输出','distribution')
    close((await record('representation')).result.expected_MSE,1.5)
    await key('representation',/原件A的概率/,'Home')
    await select('representation','查看一种可能输出','A')
    assert((await record('representation')).result.displayed_probability===0,'zero-probability displayed option')
    await select('representation','怎样输出','mean')
    assert((await record('representation')).result.original_hit_probability===1,'endpoint mean matches original')
    await reset('representation');close((await record('representation')).result.expected_MSE,.75)
    report.checks.push('representation policies, keyboard p0, zero-weight display and reset')
    report.stage='vocabulary'
    await root('vocabulary').getByRole('checkbox').check()
    close((await record('vocabulary')).result.target_probability,.5)
    await key('vocabulary',/所有图像logit加/,'End')
    const boosted=(await record('vocabulary')).result
    close(boosted.target_probability,.5);assert(boosted.image_mass>.96,'boost changes type mass only')
    await select('vocabulary','目标局部图码','0')
    assert((await record('vocabulary')).result.joint_target===3,'local mapping')
    await reset('vocabulary');report.checks.push('vocabulary restricted normalization, common boost invariance and target mapping')
    report.stage='attention'
    await select('attention','可见范围','merged')
    const wrong=(await record('attention')).result;assert(wrong.allowed===97,'wrong mask97');close(wrong.A0_after_two_layers,.2)
    await key('attention',/后文u的数值/,'Home')
    const zero=(await record('attention')).result;assert(zero.future_to_A0_two_layers&&zero.A0_after_two_layers===0,'zero input does not remove route')
    await select('attention','查看查询行','8');assert((await record('attention')).result.selected_keys.length===10,'B0 row')
    await reset('attention');report.checks.push('wrong cross-image edges, two-layer value and structural route at zero future')
    report.stage='sampling'
    await select('sampling','原始A概率','0');assert((await record('sampling')).result.given_original_A===null,'zero original conditional')
    await key('sampling',/第一步遮罩概率/,'Home');await select('sampling','第二步遮罩概率','0')
    assert((await record('sampling')).result.posterior===null,'zero terminal mask conditional')
    await reset('sampling');await select('sampling','并列处理','stable')
    assert((await record('sampling')).result.masked_positions.length===1,'stable one')
    await select('sampling','并列处理','strict');await root('sampling').getByRole('checkbox').uncheck()
    assert((await record('sampling')).result.masked_positions[0]===0,'strict non tie')
    await key('sampling',/类别温度/,'End');close((await record('sampling')).result.class_probabilities[0],.8)
    await key('sampling',/CFG权重/,'Home');close((await record('sampling')).result.class_probabilities[0],.5)
    await reset('sampling');report.checks.push('zero-event posterior, remask ties/alternate rule and CFG/temperature via native controls')
    report.stage='reduction'
    await select('reduction','怎样归约','rank');close((await record('reduction')).result.active_gradient,1.5)
    await select('reduction','怎样归约','naive');await key('reduction',/第一组样本数/,'ArrowRight')
    close((await record('reduction')).result.active_gradient,1.5)
    await key('reduction',/选Q的概率/,'Home');assert((await record('reduction')).result.task_loss_coefficients===null,'absent task')
    await reset('reduction');report.checks.push('correct rank reduction, balanced accidental equality and absent-task boundary')
    report.stage='evaluation'
    await key('evaluation',/返回文字/,'Home')
    const empty=(await record('evaluation')).result
    assert(empty.parsed===0&&empty.correct===0&&empty.accuracy_parseable===null,'cascade clamps to zero')
    assert(await root('evaluation').getByRole('slider',{name:/其中可解析/}).isDisabled(),'parsed disabled')
    assert(await root('evaluation').getByRole('slider',{name:/其中正确/}).isDisabled(),'correct disabled')
    await reset('evaluation')
    const colors=root('evaluation').getByRole('combobox',{name:'实际图像颜色',exact:true})
    const answers=root('evaluation').getByRole('combobox',{name:'后续问答说',exact:true})
    await colors.nth(0).selectOption('red');await answers.nth(0).selectOption('red');await answers.nth(1).selectOption('blue')
    assert((await record('evaluation')).result.joint===1,'paired all pass')
    await root('evaluation').locator('details.resource > summary').click()
    await key('evaluation',/独立完整模型副本/,'End')
    const multi=(await record('evaluation')).result
    close(multi.nominal_KV_single_device_MiB,231);close(multi.nominal_KV_all_replicas_MiB,924)
    await select('evaluation','分支数','1');close((await record('evaluation')).result.nominal_KV_single_device_MiB,115.5)
    await reset('evaluation');await root('evaluation').locator('details.resource > summary').click()
    report.checks.push('coverage cascade/disabled controls, paired image truth, KV replicas and branch count')
    report.stage='clipboard'
    await page.context().grantPermissions(['clipboard-read','clipboard-write'])
    const button=root('representation').getByRole('button',{name:'复制当前记录',exact:true})
    await button.click()
    const copied=JSON.parse(await page.evaluate(()=>navigator.clipboard.readText()))
    assert(copied.schema==='lab113-unified-teaching-v1'&&copied.mode==='representation','own record clipboard readback')
    assert((await root('representation').getByRole('status').innerText()).includes('已复制'),'success status')
    await reset('representation');assert((await root('representation').getByRole('status').innerText())==='','reset clears feedback even at default')
    await page.evaluate(()=>{window.__unifiedClipboard=navigator.clipboard.writeText;navigator.clipboard.writeText=async()=>{throw new Error('simulated permission failure')}})
    await button.click();assert((await root('representation').getByRole('status').innerText()).includes('手动复制'),'manual fallback')
    await page.evaluate(()=>{navigator.clipboard.writeText=window.__unifiedClipboard;delete window.__unifiedClipboard})
    await key('representation',/原件A的概率/,'ArrowRight')
    assert((await root('representation').getByRole('status').innerText())==='','input clears feedback')
    await reset('representation');report.checks.push('actual own clipboard record, reset/input feedback and simulated denial with manual fallback')
    report.stage='answers'
    const answersAll=page.locator('summary').filter({hasText:'展开完整解答'})
    assert(await answersAll.count()===6,'six answers')
    for(let i=0;i<6;i++)await answersAll.nth(i).click()
    assert(await page.locator('.katex-error').count()===0,'no KaTeX errors')
    assert(await page.locator('.katex').count()===101,'all exercise formulas rendered')
    for(let i=0;i<6;i++)await answersAll.nth(i).click()
    for(const mode of modes){const raw=root(mode).locator('details.raw');if(await raw.getAttribute('open')!==null)await raw.locator('summary').click()}
    assert(report.errors.length===0,'no browser pageerror')
    report.checks.push('six answers opened and closed, 101 rendered formulas and no runtime errors')
    report.passed=true;report.stage='complete'
  }catch(error){report.error=String(error.stack)}
  return report
}
