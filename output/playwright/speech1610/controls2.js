async page => {
  const w = mode => page.locator('[data-generation-mode="' + mode + '"]');
  const read = async mode => JSON.parse(await w(mode).locator('.raw-record pre').textContent());
  const checks=[],assert=(ok,msg)=>{if(!ok)throw Error(msg)},near=(a,b)=>Math.abs(a-b)<1e-10;
  const settle=async()=>page.waitForTimeout(40);
  async function range(locator,value){await locator.focus();await locator.press('Home');for(let i=0;i<value/10;i++)await locator.press('ArrowRight');await settle()}
  try {
    const cases={P01:[40,480,120,0,7680],P02:[240,560,0,0,7680],P03:[80,320,0,0,5760],
      P04:[0,160,0,0,3840],P09:[40,130,0,0,2160],P11:[40,120,0,80,1920]};
    for(const [key,expected] of Object.entries(cases)){
      await w('playback').getByLabel('场景').selectOption(key);await settle();
      const record=await read('playback'),r=record.saved.actual[0];
      const result=[r.first_valid_start_ms,r.last_valid_end_ms,r.closed_stall_ms,r.terminal_wait_ms,record.computed.played_by_cursor[0].playedSamples];
      assert(JSON.stringify(result)===JSON.stringify(expected),'playback '+key);
      assert((await w('playback').locator('.timeline-row small').textContent()).includes(String(expected[4])),'visible played samples');
      checks.push({playback:key,values:result,duplicate:r.duplicate_events,overflow:r.overflow_events,padding:r.device_padding_samples});
    }
    await w('playback').getByLabel('场景').selectOption('P01');
    await range(w('playback').getByRole('slider'),200);
    assert((await read('playback')).computed.played_by_cursor[0].playedSamples===1920,'stall cursor');
    checks.push({cursor:200,played:1920});
    await w('playback').getByRole('slider').press('End');
    for(const key of ['P06','P05']){
      await w('cancel').getByLabel('取消边界').selectOption(key);await settle();
      const r=(await read('cancel')).computed,p=r.cancellation_parts;
      assert(p.planned===(key==='P05'?7680:3840),'distinct plans');
      assert(p.residual===(key==='P05'?240:0),'residual');
      assert(p.before+p.residual+p.discarded+p.notAccepted===p.planned,'partition');
      assert(r.played_by_cursor[0].playedSamples===p.before,'cancel cursor');
      const summary=w('cancel').locator('details:not(.raw-record) > summary');
      if(await summary.locator('..').getAttribute('open') === null)await summary.click();
      const eventText=await summary.locator('..').innerText();
      assert(eventText.includes('取消→请求→PCM→结束'),'priority note');
      checks.push({cancel:key,planned:p.planned,before:p.before,residual:p.residual,discarded:p.discarded,notAccepted:p.notAccepted});
    }
    await range(w('cancel').getByRole('slider'),220);
    assert(JSON.stringify((await read('cancel')).computed.played_by_cursor)===JSON.stringify([{generation:0,playedSamples:1920},{generation:1,playedSamples:1920}]),'two generations');
    checks.push({cancel:'both end',cursor:220,played:[1920,1920]});
    await range(w('cancel').getByRole('slider'),110);

    for(const policy of ['row','item','planned']){
      await w('quality').getByLabel('评分口径').selectOption(policy);await settle();
      const r=(await read('quality')).computed.ratings, visible=await w('quality').locator('.stats').first().locator('strong').allTextContents();
      if(policy==='row')assert(visible[0]==='4.2'&&visible[1]==='3.5','row scores');
      if(policy==='item')assert(visible[0]==='3'&&visible[1]==='3.5','item scores');
      if(policy==='planned')assert(visible[0]==='3 — 4.5'&&visible[1]==='2.25 — 4.25','bounds');
      checks.push({quality:policy,visible,differenceBounds:r.differenceBounds});
    }
    for(const retry of ['retry','first']){
      await w('quality').getByLabel('另看完整TTS覆盖').selectOption(retry);await settle();
      const text=await w('quality').locator('.stats').last().innerText();
      assert(text.includes((retry==='first'?'16':'18')+' / 22'),'retry coverage');
      checks.push({coverage:retry,complete:retry==='first'?16:18,planned:22});
    }
    await w('quality').getByLabel('评分口径').selectOption('row');
    const train=w('training');
    for(let frame=0;frame<4;frame++){
      await train.getByLabel('查看帧').selectOption(String(frame));
      for(const shifted of [false,true]){
        await train.getByRole('checkbox').setChecked(shifted);await settle();
        const cells=await train.locator('.scroll-table tbody tr td:last-child').allTextContents();
        const r=await read('training');
        assert(cells.length===15,'training rows');
        if(shifted){assert(cells[0].startsWith('2 / ')&&cells[14]==='忽略标记 −100','shift mapping');assert((await train.locator('.stats strong').first().textContent())==='56','count56')}
        else {assert(cells[0].startsWith('1 / ')&&cells[14].startsWith('15 / '),'direct mapping')}
        assert(r.computed.displayed_frame===frame&&r.computed.double_shift===shifted,'record selection');
        checks.push({trainingFrame:frame,shifted,first:cells[0],last:cells[14]});
      }
    }
    await train.getByLabel('查看帧').selectOption('0');await train.getByRole('checkbox').uncheck();
    await train.getByLabel('检查哪一层').selectOption('denominator');await settle();
    page.speechQA.checks.push(...checks);
    return{passed:true,checks,nextView:await train.ariaSnapshot(),diagnostics:{errors:page.speechQA.errors,warnings:page.speechQA.warnings,badResponses:page.speechQA.badResponses}};
  }catch(error){page.speechQA.checks.push(...checks);return{passed:false,error:String(error),checks}}
}
