async page=>{
  const {base,slugs,cases,folder}=__CONFIG__
  const visits=[],errors=[],states=[],links=[]
  const check=(ok,msg)=>{if(!ok)throw Error(JSON.stringify(msg).slice(0,420))}
  for (const width of [320,1280]){
    const touch=width===320
    const ctx=await page.context().browser().newContext({viewport:{width,height:touch?780:920},
      hasTouch:touch,reducedMotion:'reduce',locale:'zh-CN'})
    try{
      const p=await ctx.newPage()
      p.setDefaultTimeout(8000)
      p.on('pageerror',e=>errors.push(e.message.slice(0,140)))
      p.on('response',r=>{if (r.status()>=400)errors.push([r.status(),r.url().slice(base.length)])})
      p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text().slice(0,140))})
      const press=async el=>{
        await el.evaluate(e=>e.scrollIntoView({block:'center',behavior:'instant'}))
        if(touch)await el.tap()
        else await el.press('Enter')
      }
      const main=p.locator('main')
      for(const [key,slug] of Object.entries(slugs)){
        const id=Number(key)
        await p.emulateMedia({colorScheme:'light'})
        check((await p.goto(base+slug,{waitUntil:'networkidle'})).ok(),slug)
        await p.evaluate(()=>document.fonts.ready)
        for(const px of [17,22]){
          await p.emulateMedia({colorScheme:px===22?'dark':'light'})
          await p.waitForFunction(n=>document.documentElement.classList.contains('dark')===(n===22),px)
          await p.evaluate(n=>document.documentElement.style.setProperty('--ev-doc-font-size',n+'px'),px)
          const capture=async (box,flag)=>{
            const original=p.viewportSize()
            const height=Math.ceil((await box.boundingBox()).height)+300
            if(height>original.height)await p.setViewportSize({width,height})
            await box.evaluate(e=>e.scrollIntoView({block:'center',behavior:'instant'}))
            await box.screenshot({path:folder+'/'+id+'-'+width+'-'+flag+'.png',animations:'disabled'})
            if(height>original.height)await p.setViewportSize(original)
          }
          const record=(...values)=>states.push([width,px,id,...values])
          const question=main.locator('details summary').last()
          await press(question)
          check(await question.evaluate(e=>e.parentElement.open)===(px===17),id)
          record('exercise',px===17)
          await p.evaluate(()=>{
            window.copied=[]
            Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async s=>{window.copied.push(s)}}})
          })
          const cmds=["y = y_hard - y_soft.detach() + y_soft","if not valid.any():\n    raise ValueError(\"没有可聚合的有效位置\")\nif not np.isfinite(values[valid]).all():\n    raise ValueError(\"有效位置含非有限值\")\nselected = np.where(valid[:, None], values, 0.0)\npooled = selected.sum(axis=0) / valid.sum()","python padding_check.py --width 2\npython padding_check.py --width 4\npython padding_check.py --width 11 --pad -20","{\n  \"id\": \"R04_output_16001\",\n  \"prepared_waveform\": {\n    \"dtype\": \"<f4\",\n    \"layout\": \"time\",\n    \"channels\": 1,\n    \"sample_rate_hz\": 16000,\n    \"sample_frames\": 16001,\n    \"valid_duration_seconds\": 1.0000625\n  },\n  \"features\": {\n    \"raw_shape\": [80, 100],\n    \"padded_shape\": [80, 3000],\n    \"padding_policy\": \"pad_waveform_to480000_before_frontend\",\n    \"valid_frame_policy\": \"not_assigned_by_shape\",\n    \"encoder_or_asr_run\": false\n  }\n}","python -X utf8 labs/104-audio-inputs/length_contract_probe.py --results-root labs/104-audio-inputs/results --out labs/104-audio-inputs/results/my-length-contract"]
          const blocks=main.locator('div.language-python,div.language-json,div.language-powershell,div.language-sh')
          check(await blocks.count()===cmds.length,[id,'commands'])
          for(const [i,expected] of cmds.entries()){
            const block=blocks.nth(i)
            if(!await block.isVisible())await press(block.locator('xpath=ancestor::details[1]').locator('summary').first())
            await block.hover()
            await press(block.locator('button.copy'))
            await p.waitForFunction(n=>window.copied.length===n,i+1)
            const value=await p.evaluate(n=>window.copied[n],i)
            check(value.trimEnd()===expected,[i,value.slice(0,120),expected.slice(0,120)])
            record('command',i,value.trimEnd())
          }

          const same=(a,b)=>check(JSON.stringify(a)===JSON.stringify(b),[a,b])
          const d=cases.variants
          const panel=name=>main.locator('.audio-input-lab[data-mode='+name+']')
          const value=(box,key)=>box.locator('[data-value="'+key+'"]').textContent()
          const tab=(box,i)=>press(box.locator('.button-row button').nth(i))
          const copy=async box=>{
            await press(box.locator('.copy-row button'))
            return JSON.parse(await p.evaluate(()=>window.copied.at(-1)))
          }
          const audioSrc=async(box,names)=>{
            const actual=await box.locator('audio').evaluateAll(xs=>xs.map(el=>el.src))
            same(actual,names.map(key=>base+'labs/104-audio/'+key+'.wav'))
          }
          const timing=panel('timing')
          for(const key of ['tone_1k_16k','relabel_8k']){
            await timing.locator('select').selectOption(key)
            await audioSrc(timing,[key])
            const got=await copy(timing)
            same(got.payload_sha256,d.audio[key].payload_sha256)
            same(await value(timing,'timing-duration'),got.duration_seconds+' 秒')
            same(await value(timing,'timing-peak'),got.measured_peak_hz+' Hz')
            record('timing',key,got.duration_seconds,got.measured_peak_hz)
          }
          const res=panel('resample')
          await tab(res,0)
          for(const name of ['source','naive','filtered']){
            await res.locator('select').selectOption(name)
            await audioSrc(res,['R03_'+name+(name==='source'?'_48k':'_16k')])
            const got=await copy(res)
            const num=name==='source'?null:Number(await value(res,'resample-4k'))
            if(num!==null)check(Math.abs(num-d.resample.observed[name+'_4k_amplitude'])<5.01e-7,name)
            record('filter',got.selected,num)
          }
          await tab(res,1)
          for(const key of ['alias_3k_8k','alias_5k_8k']){
            await res.locator('select').selectOption(key)
            await audioSrc(res,[key])
            const text=await value(res,'alias-same')
            check(text.includes('PCM载荷完全相同'),text)
            record('alias',key,text)
          }
          const ch=panel('channels')
          for(const policy of ['stereo','mean']){
            await ch.locator('select').selectOption(policy)
            await audioSrc(ch,[policy==='mean'?'mono_mean':'stereo_opposed'])
            const text=await value(ch,'channel-rms')
            same(text,policy==='mean'?'0':'0.35355 / 0.35355')
            record('channels',policy,text)
          }
          const win=panel('windows')
          for(const n of [8000,16000,16001,480000]){
            await win.locator('select').first().selectOption(String(n))
            for(const protocol of ['valid','center','whisper']){
              await win.locator('select').last().selectOption(protocol)
              const frames=Math.floor((n-(protocol==='valid'?400:0))/160)+Number(protocol!=='whisper')
              same(await value(win,'window-frames'),String(frames))
              for(const key of ['Home','End']){
                await win.locator('input').press(key)
                const i=key==='Home'?0:frames-1
                const start=i*160-(protocol==='valid'?0:200)
                const info=await value(win,'window-bounds')
                check(info.includes('['+start+', '+(start+400)+')'),[n,protocol,info])
                record('window',n,protocol,i,start,frames)
              }
            }
          }
          const mel=panel('mel')
          for(const preset of ['unit','silence','large','exercise']){
            await mel.locator('select').selectOption(preset)
            const a=await copy(mel)
            const nums=await mel.locator('[data-value^=mel-]').evaluateAll(xs=>xs.map(x=>Number(x.textContent)))
            check(nums.length===2&&nums.every((x,i)=>Math.abs(x-a.normalized[i])<5.01e-7),nums)
            record('mel',preset,a.powers,nums)
          }
          const codec=panel('codec')
          await tab(codec,0)
          for(let n=1;n<=3;n++){
            await codec.locator('input').press(n===1?'Home':'ArrowRight')
            const a=await copy(codec)
            same(a.indices.length,n)
            same(JSON.parse(await value(codec,'rvq-indices')),a.indices)
            record('rvq',n,a.indices,a.squaredError)
          }
          await tab(codec,1)
          for(const rate of [24000,48000]){
            await codec.locator('select').first().selectOption(String(rate))
            for(const k of rate===24000?[2,4,8,16,32]:[2,4,8,16]){
              await codec.locator('select').last().selectOption(String(k))
              same(await value(codec,'codec-rate'),(rate/320*k*10/1000)+' kbps')
              record('rate',rate,k,rate/320*k*10)
            }
          }
          await tab(codec,2)
          for(const key of ['24k','48k']){
            await codec.locator('select').selectOption(key)
            const bytes=Number(await value(codec,'container-bytes'))
            same(bytes,d.codec['container_'+key].total_bytes)
            record('bytes',key,bytes)
          }
          const mask=panel('masks')
          await tab(mask,0)
          for(const n of [8000,16000,16001]){
            await mask.locator('select').first().selectOption(String(n))
            for(const key of ['center','whole_window','overlap']){
              await mask.locator('select').last().selectOption(key)
              const valid=i=>key==='center'?160*i<n:key==='overlap'?160*i-200<n:160*i>=200&&160*i+200<=n
              const count=Array.from({length:3000},(_,i)=>i).filter(valid).length
              same(await value(mask,'mask-count'),String(count))
              for(const action of ['Home','End']){
                await mask.locator('input').press(action)
                const i=Number(await mask.locator('input').inputValue())
                const label=await value(mask,'mask-selected')
                check(label.includes('→ '+(valid(i)?'选中':'不选中')),label)
                record('mask',n,key,i,count,valid(i))
              }
            }
          }
          await tab(mask,1)
          for(let i=0;i<8;i++){
            for(let j=0;j<3;j++){
              const el=mask.locator('input').nth(j)
              if(await el.isChecked()!==Boolean((i>>j)&1)){
                if(touch)await el.tap()
                else await el.press('Space')
              }
            }
            const a=await copy(mask)
            const pooled=Number(await value(mask,'attention-pooled'))
            check(Math.abs(pooled-a.pooled)<5.01e-7,[pooled,a])
            same(await value(mask,'attention-denominator'),String(a.denominator))
            record('attention',i,a.denominator,pooled)
          }
          const trace=panel('trace')
          for(const info of d.traces){
            await trace.locator('select').selectOption(info.id)
            const current=await copy(trace)
            same(current,info)
            const text=await value(trace,'trace-samples')
            same(text,info.prepared_waveform.sample_frames+' 点 / 16000 Hz')
            record('trace',info.id,text)
          }
          const pair=main.locator('.audio-pair'),box=pair.locator('.signal-deltas')
          const range=box.locator('input[type=range]')
          const names=Object.keys(d.audio)
          for(const [i,data] of cases.scores.series.entries()){
            await pair.locator('select').selectOption(String(i))
            const spec=cases.scores.signal[i]
            const keys=[spec.left,spec.right]
            for(const key of keys)if(!names.includes(key))names.push(key)
            await audioSrc(pair,keys)
            const reported=await pair.locator('tbody tr').evaluateAll(rs=>rs.map(r=>Array.from(r.cells,x=>x.textContent).slice(1)))
            same(reported,[[String(spec.mel_frames),spec.mel_mean_abs.toFixed(5)],[String(spec.positions),spec.encoder_mean_abs.toFixed(5)]])
            record('pair',i,reported)
            for(const [j,key] of ['mel','encoder'].entries()){
              await press(box.locator('.levels button').nth(j))
              const list=data[key],peak=Math.max(...list)
              same(await box.locator('.scale b').textContent(),peak.toFixed(8))
              same(await box.locator('svg rect').count(),list.length+1)
              const heights=await box.locator('svg rect').evaluateAll(xs=>xs.slice(1).map(x=>x.height.baseVal.value))
              check(heights.every((h,t)=>Math.abs(h-(peak?120*list[t]/peak:0))<1e-5),[key,i])
              for(const action of ['start','middle','end','peak','move']){
                let expected
                if(action==='start'||action==='end'){
                  await range.press(action==='start'?'Home':'End')
                  expected=action==='start'?0:list.length-1
                }else if(action==='middle'){
                  await press(box.locator('.jumps button').first())
                  expected=list.length/2
                }else if(action==='peak'){
                  const btn=box.locator('.jumps button').last()
                  same(await btn.isDisabled(),peak===0)
                  if(peak)await press(btn)
                  expected=peak?list.indexOf(peak):list.length-1
                }else if(touch){
                  const svg=box.locator('svg')
                  await svg.evaluate(e=>e.scrollIntoView({block:'center',behavior:'instant'}))
                  const rect=await svg.boundingBox()
                  await svg.tap({position:{x:rect.width*.352,y:rect.height*.5}})
                }else{
                  const before=Number(await range.inputValue())
                  await range.press('ArrowLeft')
                  expected=Math.max(before-1,0)
                }
                const pos=Number(await range.inputValue())
                if(expected!==undefined)same(pos,expected)
                else check(Math.abs(pos-list.length*.352)<2,['touch',pos])
                same(await box.locator('.location').textContent(),(j?'位置 ':'帧 ')+pos+' · '+pos*(j?20:10)+' ms')
                const delta=await box.locator('.delta').textContent()
                same(delta,list[pos].toFixed(8))
                record('delta',i,key,action,pos,delta)
                if(i===3&&action==='middle'&&j===Number(px===22))await capture(box,'axis'+px)
              }
            }
          }
          same(names.length,13)
          const decoded=await p.evaluate(async ({base,names})=>{
            const ctx=new OfflineAudioContext(1,16000,16000)
            const out=[]
            for(const key of names){
              const res=await fetch(base+'labs/104-audio/'+key+'.wav')
              const data=await res.arrayBuffer()
              const hash=await crypto.subtle.digest('SHA-256',data)
              const decoded=await ctx.decodeAudioData(data)
              out.push([key,Array.from(new Uint8Array(hash),n=>n.toString(16).padStart(2,'0')).join(''),decoded.numberOfChannels,decoded.duration])
            }
            return out
          },{base,names})
          for(const [key,hash,ch,duration] of decoded){
            if(d.audio[key]){
              same(hash,d.audio[key].source.sha256)
              same(ch,d.audio[key].channels)
              check(Math.abs(duration-d.audio[key].duration_seconds)<=1/16000,key)
            }
            record('audio',key,hash,ch,duration)
          }
          const delta=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
          check(delta<=1,[id,width,px,delta])
          visits.push([width,px,id,delta])
        }
        for(const el of await main.locator('a[href*=".zip"]').all()){
          const url=await el.evaluate(e=>e.href)
          check(url.startsWith(base),url)
          const label=await el.evaluate(e=>e.nextElementSibling?.innerText||'')
          check(label.includes(url.includes('speech-clock')?'ZIP 5.2 MB':'ZIP 87.1 KB'),[url,label])
          const result=await p.evaluate(async path=>{
            const res=await fetch(path,{cache:'no-store'})
            if(!res.ok)throw Error(path)
            const blob=await res.arrayBuffer()
            const hash=await crypto.subtle.digest('SHA-256',blob)
            return [blob.byteLength,Array.from(new Uint8Array(hash),n=>n.toString(16).padStart(2,'0')).join('')]
          },url)
          check(result[1]===cases.packages[url.slice(base.length)].sha256,result)
          links.push([width,id,url.slice(base.length),...result])
        }
      }
    }finally{await ctx.close()}
  }
  return {visits,errors,links,states}
}
