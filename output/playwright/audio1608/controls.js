async (page) => {
  const checks=[], audio=[];
  const w = m => page.locator('.audio-input-lab[data-mode="'+m+'"]');
  const value = (m,key) => w(m).locator('[data-value="'+key+'"]');
  const eq = async(m,key,want) => { const got=(await value(m,key).textContent()).trim(); if(got!==String(want))throw Error(m+'/'+key+': '+got+' != '+want); checks.push({m,key,value:got}); };
  const near = async(m,key,want) => {const got=Number(await value(m,key).textContent());if(Math.abs(got-want)>1e-6)throw Error(key+': '+got);checks.push({m,key,value:got});};
  const sampleAudio=async(m,seconds) => {
    const result=await w(m).locator('audio').evaluate(async a=>{
      const automatic=a.autoplay,preload=a.preload;a.muted=true;
      if(a.readyState<1)await new Promise((resolve,reject)=>{a.addEventListener('loadedmetadata',resolve,{once:true});a.addEventListener('error',()=>reject(Error('media error')),{once:true});a.load();});
      await a.play();const r={src:new URL(a.currentSrc).pathname,duration:a.duration,playing:!a.paused,automatic,preload};a.pause();return r;
    });
    if(Math.abs(result.duration-seconds)>1e-6||!result.playing||result.automatic||result.preload!=='none')throw Error(JSON.stringify(result));audio.push(result);
  };
  try {
    const initial=await page.evaluate(()=>({widgets:document.querySelectorAll('.audio-input-lab').length,rootWidth:document.documentElement.scrollWidth,viewport:innerWidth,labels:Array.from(document.querySelectorAll('.audio-input-lab')).map(e=>({mode:e.dataset.mode,label:e.getAttribute('aria-labelledby'),resolved:!!document.getElementById(e.getAttribute('aria-labelledby'))})),ids:Array.from(document.querySelectorAll('[id]')).map(e=>e.id)}));
    if(initial.widgets!==8||initial.rootWidth>initial.viewport||initial.labels.some(x=>!x.resolved)||new Set(initial.ids).size!==initial.ids.length)throw Error('Initial structure '+JSON.stringify(initial));
    checks.push({initial:{...initial,ids:initial.ids.length}});
    await eq('timing','timing-duration','1 秒');await eq('timing','timing-peak','1000 Hz');await sampleAudio('timing',1);
    await w('timing').getByRole('combobox').selectOption('relabel_8k');await eq('timing','timing-duration','2 秒');await eq('timing','timing-peak','500 Hz');await sampleAudio('timing',2);
    await w('timing').screenshot({path:'output/playwright/audio1608/desktop-timing.png'});
    for(const choice of ['source','naive','filtered']) {await w('resample').getByRole('combobox').selectOption(choice);await sampleAudio('resample',1);if(choice==='naive')await near('resample','resample-4k',.25);if(choice==='filtered'){await near('resample','resample-4k',.000102);await eq('resample','resample-db','-67.83 dB');}}
    await w('resample').getByRole('button',{name:'3k与5k为何相同',exact:true}).click();
    for(const choice of ['alias_3k_8k','alias_5k_8k']){await w('resample').getByRole('combobox').selectOption(choice);await sampleAudio('resample',1);}
    checks.push({alias:(await value('resample','alias-same').textContent()).trim()});
    await sampleAudio('channels',1);await w('channels').getByRole('combobox').selectOption('mean');await eq('channels','channel-rms','0');await sampleAudio('channels',1);
    const pause=await page.evaluate(async()=>{const [a,b]=document.querySelectorAll('.audio-input-lab audio');a.muted=b.muted=true;a.loop=true;await a.play();await b.play();const r={firstPaused:a.paused,secondPlaying:!b.paused};a.loop=false;a.pause();b.pause();return r;});
    if(!pause.firstPaused||!pause.secondPlaying)throw Error('audio exclusivity');checks.push({pause});
    for(const [protocol,count] of [['valid',98],['center',101],['whisper',100]]){await w('windows').getByRole('combobox').nth(1).selectOption(protocol);await eq('windows','window-frames',count);}
    await w('windows').getByRole('combobox').first().selectOption('480000');await eq('windows','window-frames',3000);
    await w('windows').getByRole('slider').press('End');checks.push({lastWindow:await value('windows','window-bounds').textContent()});
    await w('windows').getByRole('combobox').first().selectOption('8000');await eq('windows','window-frames',50);
    if(await w('windows').getByRole('slider').inputValue()!=='49')throw Error('window index not clamped');
    for(const [preset,a,b] of [['unit',-1,1],['silence',-1.5,-1.5],['large',-.5,1.5],['exercise',1.174743,-.825257]]){await w('mel').getByRole('combobox').selectOption(preset);await near('mel','mel-0',a);await near('mel','mel-1',b);}
    await w('mel').screenshot({path:'output/playwright/audio1608/desktop-mel.png'});
    await w('codec').getByRole('slider').press('Home');await eq('codec','rvq-indices','[1]');await near('codec','rvq-error',.32);
    await w('codec').getByRole('slider').press('ArrowRight');await eq('codec','rvq-indices','[1, 2]');await near('codec','rvq-error',.02);
    await w('codec').getByRole('slider').press('End');await eq('codec','rvq-indices','[1, 2, 1]');await near('codec','rvq-error',0);
    await w('codec').screenshot({path:'output/playwright/audio1608/desktop-rvq.png'});
    await w('codec').getByRole('button',{name:'每秒多少编号',exact:true}).click();await eq('codec','codec-rate','1.5 kbps');
    await w('codec').getByRole('combobox').nth(1).selectOption('32');await eq('codec','codec-rate','24 kbps');
    await w('codec').getByRole('combobox').first().selectOption('48000');await eq('codec','codec-rate','24 kbps');
    if(await w('codec').getByRole('combobox').nth(1).inputValue()!=='16')throw Error('unsupported codebook selection');
    await w('codec').getByRole('combobox').nth(1).selectOption('4');await eq('codec','codec-rate','6 kbps');
    await w('codec').getByRole('button',{name:'文件多出哪些字节',exact:true}).click();await eq('codec','container-bytes','254');await w('codec').getByRole('combobox').selectOption('48k');await eq('codec','container-bytes','1593');
    for(const [policy,count] of [['center',100],['whole_window',97],['overlap',102]]){await w('masks').getByRole('combobox').nth(1).selectOption(policy);await eq('masks','mask-count',count);}
    await w('masks').getByRole('combobox').first().selectOption('8000');await eq('masks','mask-count',52);
    await w('masks').getByRole('combobox').first().selectOption('16001');await w('masks').getByRole('combobox').nth(1).selectOption('center');await eq('masks','mask-count',101);
    await w('windows').getByRole('combobox').first().selectOption('16001');await eq('windows','window-frames',100);
    await w('masks').getByRole('button',{name:'key、query与平均',exact:true}).click();await near('masks','attention-output-0',14.451066);await near('masks','attention-output-1',7.5);
    await w('masks').getByRole('checkbox').nth(0).check();await near('masks','attention-output-0',17.310586);await near('masks','attention-output-1',15);
    await w('masks').getByRole('checkbox').nth(1).check();await near('masks','attention-pooled',8.655293);await eq('masks','attention-denominator',2);
    await w('masks').getByRole('checkbox').nth(2).check();await near('masks','attention-pooled',17.310586);await eq('masks','attention-denominator',1);
    for(const name of ['R01_resampled_16k','R03_naive_16k','R03_filtered_16k','R04_output_16001']){await w('trace').getByRole('combobox').selectOption(name);await eq('trace','trace-samples',(name==='R04_output_16001'?16001:16000)+' 点 / 16000 Hz');}
    await eq('trace','trace-duration','1.0000625 秒');
    await page.context().grantPermissions(['clipboard-read','clipboard-write']);
    for(const m of ['timing','resample','channels','windows','mel','codec','masks','trace']){
      await w(m).getByRole('button',{name:'复制此处数据',exact:true}).click();
      const copied=await page.evaluate(()=>navigator.clipboard.readText());const raw=await w(m).locator('details.raw pre').textContent();
      if(JSON.stringify(JSON.parse(copied))!==JSON.stringify(JSON.parse(raw)))throw Error('copy mismatch '+m);
      await w(m).locator('details.raw summary').click();if(!await w(m).locator('details.raw pre').isVisible())throw Error('raw closed');await w(m).locator('details.raw summary').click();checks.push({copied:m,characters:copied.length});
    }
    await page.evaluate(()=>{window.savedClipboardWrite=navigator.clipboard.writeText.bind(navigator.clipboard);navigator.clipboard.writeText=async()=>{throw Error('intentional test denial');};});
    await w('trace').getByRole('button',{name:'复制此处数据',exact:true}).click();
    if(!await w('trace').locator('details.raw pre').isVisible()||!(await w('trace').getByRole('status').textContent()).includes('手动'))throw Error('copy fallback');
    await page.evaluate(()=>{navigator.clipboard.writeText=window.savedClipboardWrite;delete window.savedClipboardWrite;});
    checks.push({copyFallback:'visible raw data and manual-copy notice after intentional API denial'});
    return {passed:true,checks,audio,auditory_review:false};
  } catch(error){console.log(JSON.stringify({passed:false,checks,audio,error:String(error)}));throw error;}
}
