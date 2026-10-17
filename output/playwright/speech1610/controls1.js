async page => {
  const w = mode => page.locator('[data-generation-mode="' + mode + '"]');
  const read = async mode => JSON.parse(await w(mode).locator('.raw-record pre').textContent());
  const checks = [];
  const assert = (ok, message) => { if (!ok) throw Error(message); };
  const near = (a,b) => Math.abs(a-b)<1e-10;
  const settle = async () => page.waitForTimeout(35);
  async function range(locator,value) {
    await locator.focus();
    await locator.press('Home');
    const step = Number(await locator.getAttribute('step'));
    for(let i=0;i<Math.round(value/step);i++) await locator.press('ArrowRight');
    await settle();
  }
  try {
    for(const percent of [0,25,50,100]){
      await range(w('condition').getByRole('slider'),percent);
      const r=(await read('condition')).computed, p=percent/100;
      assert(near(r.meanMSE,4*p*(1-p))&&near(r.fixedAMSE,4*(1-p)),'condition '+percent);
      const visible=await w('condition').locator('.loss-list strong').allTextContents();
      assert(near(Number(visible[0]),r.meanMSE),'visible condition');
      checks.push({condition:percent,mean:r.prediction,mse:r.meanMSE});
    }
    await range(w('condition').getByRole('slider'),50);
    for(const increment of [0,1,.8]){
      await range(w('history').getByRole('slider'),increment);
      const r=(await read('history')).computed;
      assert(near(r.increment,increment),'increment');
      if(increment===1)assert(r.freeMSE===0,'perfect increment');
      if(increment===.8)assert(near(r.freeMSE,14/75)&&near(r.teacherMSE,.04),'history baseline');
      checks.push({increment,teacher:r.teacherMSE,free:r.freeMSE});
    }
    await w('history').getByRole('combobox').selectOption('truncated_probabilities');await settle();
    assert((await read('history')).computed.stopping.status==='truncated','stop equality');
    assert((await w('history').locator('.callout').textContent()).includes('截断'),'visible truncation');
    checks.push({stop:'truncated'});
    await w('history').getByRole('combobox').selectOption('probabilities');

    await w('duration').getByRole('button',{name:'全空',exact:true}).click();await settle();
    let d=(await read('duration')).computed;
    assert(d.expansion.loss===null&&d.batch.pooled===null&&!d.includeSecond,'empty duration');
    checks.push({duration:'empty',loss:d.expansion.loss,batch:d.batch.pooled});
    await w('duration').getByRole('button',{name:'原例',exact:true}).click();await settle();
    d=(await read('duration')).computed;
    assert(d.expansion.frames===6&&near(d.expansion.loss,4/3)&&near(d.batch.pooled,23/18),'duration baseline');
    checks.push({duration:'baseline',frames:6,gradient:d.expansion.gradient,pooled:d.batch.pooled});
    await w('duration').getByRole('button',{name:'同长但错一帧',exact:true}).click();await settle();
    d=(await read('duration')).computed;
    assert(d.expansion.frames===6&&d.expansion.numerator===177,'same length');
    checks.push({duration:'same length',numerator:d.expansion.numerator});
    for(const label of ['A的时长','B的时长','C的时长','D的时长'])await w('duration').getByLabel(label).selectOption('4');
    await settle();d=(await read('duration')).computed;
    assert(d.expansion.frames===16&&d.batch.storageFrames===16,'storage growth');
    checks.push({duration:'all4',frames:16,storage:16});
    await w('duration').getByRole('button',{name:'原例',exact:true}).click();
    await w('duration').getByRole('checkbox').uncheck();await settle();
    assert(near((await read('duration')).computed.batch.pooled,4/3),'exclude second');
    await w('duration').getByRole('checkbox').check();

    const expected={plain:{rows:4,missing:0,history:[[0,0],[0,1],[0,2],[1,0]]},
      one:{rows:5,missing:2,history:[[0,0],[1,0],[0,1],[0,2],[2,0]]},
      ramp:{rows:6,missing:3,history:[[0,0],[1,0],[0,1],[2,0]]}};
    for(const pattern of ['plain','one','ramp']){
      await w('codec').getByLabel('生成顺序').selectOption(pattern);await settle();
      for(const rows of [0,4,expected[pattern].rows]){
        await w('codec').getByLabel('已完成生成行').selectOption(String(rows));await settle();
        const r=(await read('codec')).computed;
        assert(r.valid===12&&r.rows===expected[pattern].rows,'codec size');
        assert(JSON.stringify(r.history)===JSON.stringify(expected[pattern].history),'codec history');
        if(rows===0)assert(r.missing.length===12&&r.completeFrames.length===0,'empty prefix');
        if(rows===4)assert(r.missing.length===expected[pattern].missing,'codec tail');
        if(rows===expected[pattern].rows)assert(r.missing.length===0&&r.completeFrames.length===4,'full inverse');
        checks.push({codec:pattern,rows,missing:r.missing.length,completeFrames:r.completeFrames.length});
      }
    }
    await w('codec').getByRole('button',{name:'选择原坐标3,2，编号0',exact:true}).click();await settle();
    const zero=(await read('codec')).computed;
    assert(zero.target.value===0&&zero.history.length===11,'ordinary zero target');
    checks.push({codec:'zero selected',target:zero.target,history:zero.history.length});
    await w('codec').getByRole('button',{name:'选择原坐标1,1，编号2',exact:true}).click();
    await w('codec').getByLabel('生成顺序').selectOption('one');
    await w('codec').getByLabel('已完成生成行').selectOption('4');
    page.speechQA.checks.push(...checks);
    return {passed:true,checks,diagnostics:{errors:page.speechQA.errors,warnings:page.speechQA.warnings,badResponses:page.speechQA.badResponses}};
  } catch(error) { page.speechQA.checks.push(...checks); return {passed:false,error:String(error),checks}; }
}
